"""Cross-check source identities, independent element arithmetic, buffer bytes and real outside CLI runs."""
from pathlib import Path
import copy,hashlib,itertools,json,shutil,struct,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[1];L=R/'labs/128-chatglm-context-budget';O=R/'research/chatglm-primary-v1/cache-check-v1';O.mkdir(exist_ok=False)
(O/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
read=lambda p:json.loads(p.read_bytes());sha=lambda b:hashlib.sha256(b).hexdigest();c=read(L/'case-v1.json');v=read(L/'results/cpu-v2/report.json');old=read(L/'results/cpu-v1/report.json')
for key in old:
    if key not in ['sources','toy_probes']:assert old[key]==v[key],key
for a,b in zip(old['toy_probes'],v['toy_probes']):
    for key in a:assert a[key]==b[key],key
for row,out in zip(c['releases'],v['release_ledgers']):
    p=R/'.references/chatglm-primary-v1/hf'/row['id']/'config.json';src=read(p);assert sha(p.read_bytes())==row['source']['config_sha256']
    assert row['layers']==src['num_layers'] and row['query_heads']==src['num_attention_heads']
    assert row['kv_heads']==(src['multi_query_group_num'] if src.get('multi_query_attention') else src['num_attention_heads'])
    assert row['head_dim']==src.get('kv_channels',src['hidden_size']//src['num_attention_heads'])
    assert row['sequence_length']==src.get('seq_length',src.get('max_sequence_length'))
    if row['tokenizer_max_length_text'] is not None:
        t=p.with_name('tokenizer_config.json');assert str(read(t)['model_max_length'])==row['tokenizer_max_length_text'] and sha(t.read_bytes())==row['tokenizer_config_sha256']
    def independently_sum(tokens):
        return sum(tokens*row['head_dim']*row['bytes_per_element'] for _layer in range(row['layers']) for _group in range(row['kv_heads']) for _key_or_value in range(2))
    assert out['full_declared_window_KV_bytes']==independently_sum(row['sequence_length'])
    assert out['at_comparison_tokens_KV_bytes']==independently_sum(c['comparison_tokens'])
    assert out['full_declared_window_KV_GiB']==out['full_declared_window_KV_bytes']/1073741824
byid={x['id']:x for x in v['release_ledgers']};assert byid['glm-4-9b-chat']['full_declared_window_KV_GiB']==5 and byid['glm-4-9b-chat-1m']['full_declared_window_KV_GiB']==80
toy=c['toy'];hashes=[]
for probe in v['toy_probes']:
    t,g=probe['tokens'],probe['kv_groups'];n=toy['layers']*toy['batch']*t*g*toy['head_dim'];compact=list(range(n))
    repeat=[(((a*toy['batch']+b)*t+s)*g+h//(toy['query_heads']//g))*toy['head_dim']+d for a,b,s,h,d in itertools.product(range(toy['layers']),range(toy['batch']),range(t),range(toy['query_heads']),range(toy['head_dim']))]
    for label,indices in [('compact',compact),('expanded',repeat)]:
        for name,values in [('k',[i%65536 for i in indices]),('v',[(7*i+3)%65536 for i in indices])]:
            raw=struct.pack('<'+'H'*len(values),*values);assert sha(raw)==probe[label+'_'+name+'_sha256'];hashes.append(sha(raw))
    assert probe['compact_buffer_bytes']==2*n*2 and probe['materialized_query_head_buffer_bytes']==2*len(repeat)*2
assert len(hashes)==8 and v['toy_compact_ratio']==16
assert [(r['fits_model_declaration'],r['fits_combined_declared_guard']) for r in v['budget_cases']]==[(True,True),(True,False),(True,True),(True,False)]
assert v['sources'][1]['sha256']==sha((L/'inspect_cache.py').read_bytes())
parent=Path(tempfile.gettempdir()).resolve();temporary=Path(tempfile.mkdtemp(prefix='llm-chatglm-budget-')).resolve();assert temporary!=parent and temporary.is_relative_to(parent)
work=temporary/'中文练习';work.mkdir();runs=[]
try:
    for name in ['inspect_cache.py','case-v1.json']:(work/name).write_bytes((L/name).read_bytes())
    def run(label,args,expected=0):
        r=subprocess.run([sys.executable,'-B','-X','utf8',str(work/'inspect_cache.py'),*args],cwd=work,capture_output=True,text=True,encoding='utf-8',timeout=30)
        runs.append({'label':label,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr});assert r.returncode==expected,runs[-1]
    run('default',['--out','default']);assert read(work/'default/report.json')==v
    (O/'outside-default-report.json').write_bytes((work/'default/report.json').read_bytes());before=sha((work/'default/report.json').read_bytes())
    run('existing-output',['--out','default'],2);assert sha((work/'default/report.json').read_bytes())==before
    short=copy.deepcopy(c);short['comparison_tokens']=1024;(work/'case-short.json').write_bytes((json.dumps(short,ensure_ascii=False)+'\n').encode('utf-8'))
    run('short-comparison',['--case','case-short.json','--out','short']);s=read(work/'short/report.json')
    for a,b in zip(s['release_ledgers'],v['release_ledgers']):assert a['at_comparison_tokens_KV_bytes']*2==b['at_comparison_tokens_KV_bytes'] and a['full_declared_window_KV_bytes']==b['full_declared_window_KV_bytes']
    (O/'outside-short-report.json').write_bytes((work/'short/report.json').read_bytes())
    cases=[]
    for label,change in [
        ('boolean-layers',lambda x:x['releases'][0].update(layers=True)),
        ('nondividing-kv',lambda x:x['releases'][1].update(kv_heads=3)),
        ('oversized-probe',lambda x:x['toy'].update(long_tokens=1000000000)),
        ('wrong-dtype-width',lambda x:x['releases'][0].update(bytes_per_element=4)),
        ('comparison-over-short-model',lambda x:x.update(comparison_tokens=4096)),
        ('unknown-budget-release',lambda x:x['budget_cases'][0].update(release='missing')),
        ('negative-token-count',lambda x:x['budget_cases'][0].update(prompt_tokens=-1)),
        ('empty-budget-id',lambda x:x['budget_cases'][0].update(id=''))]:
        x=copy.deepcopy(c);change(x);cases.append((label,json.dumps(x,ensure_ascii=False)))
    cases += [('duplicate-json','{"schema":1,"schema":2}'),('nonfinite-json','{"bad":NaN}')]
    for label,raw in cases:
        path=work/(label+'.json');path.write_bytes(raw.encode('utf-8'));run(label,['--case',path.name,'--out','rejected-'+label],2);assert not (work/('rejected-'+label)).exists()
    (work/'Report.JSON').write_bytes((work/'case-v1.json').read_bytes());run('reserved-filename',['--case','Report.JSON','--out','reserved'],2);assert not (work/'reserved').exists()
finally:
    resolved=temporary.resolve();assert resolved==temporary and resolved.is_relative_to(parent) and resolved.name.startswith('llm-chatglm-budget-');shutil.rmtree(resolved)
result={'passed':True,'scope':'source fields, integer element accounting and actual tiny uint16 layout, not model cache or peak profiling','release_sources_checked':7,'independent_buffer_hashes_checked':8,'canonical_operations':v['operations'],'v1_v2_common_results_equal':True,'successful_outside_runs':2,'expected_refusals':len(runs)-2,'cli_runs':runs,'temporary_cleaned':not temporary.exists(),'model_forwards':0,'GPU_runs':0}
(O/'report.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf-8'));print(json.dumps({k:x for k,x in result.items() if k!='cli_runs'}))
