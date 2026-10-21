"""Bounded source identity and authored CPU contract checks, without upstream execution."""
import copy,hashlib,importlib.util,json,math,shutil,subprocess,sys,tempfile
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'research/glm-primary-intake-v1/verification-v1';O.mkdir(exist_ok=False)
(O/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=read(R/'research/manifests/glm-primary-intake-v1.json');identities=[]
def visit(value):
    if isinstance(value,dict):
        if all(k in value for k in ('path','bytes','sha256')):
            p=R/value['path'];assert p.stat().st_size==value['bytes'] and sha(p)==value['sha256'];identities.append(value['path'])
        for child in value.values():visit(child)
    elif isinstance(value,list):
        for child in value:visit(child)
visit(manifest)
assert len(manifest['pages'])==16 and manifest['actual_reading']['new_full_papers']==1
assert len(manifest['actual_reading']['png_pages_actually_viewed'])==11
L=R/'labs/126-glm-blank-infilling';spec=importlib.util.spec_from_file_location('authored_glm_layout',L/'inspect_layout.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
case=read(L/'case-v1.json');report=read(L/'results/cpu-v2/report.json')
assert report['layout']['inputs']==['小雨','把','<mask>','放进','<mask>','<sop>','箱子','里','<sop>','红球']
assert report['layout']['targets'][5:]==['箱子','里','<eop>','红球','<eop>']
assert report['layout']['position_1']==[0,1,2,3,4,4,4,4,2,2]
assert report['layout']['position_2']==[0,0,0,0,0,1,2,3,1,2]
assert report['layout']['loss_mask']==[0]*5+[1]*5
assert report['layout']['visible_edges']==65
flow=report['information_flow'];assert flow['uniform_average_correct_two_layers']['exact']=='0'
assert flow['uniform_average_wrong_one_layer']['exact']=='0' and flow['uniform_average_wrong_two_layers']['exact']=='1/12'
assert 6 not in flow['correct_reachable'] and 6 in flow['wrong_prefix_reachable']
assert math.isclose(report['perplexity_example']['correct_perplexity'],math.sqrt(8))
assert math.isclose(report['perplexity_example']['literal_paper_equation4_without_log'],math.exp(-.375))
for source in report['sources']:assert sha(L/source['name'])==source['sha256']
v1=read(L/'results/cpu-v1/report.json');assert {k:v for k,v in v1.items() if k!='sources'}=={k:v for k,v in report.items() if k!='sources'}

layouts=0
for size in range(1,9):
    for start in range(size):
        for end in range(start+1,size+1):
            c={**case,'tokens':[f't{i}' for i in range(size)],'spans':[[start,end]],'generation_order':[0]}
            row=mod.layout(c);a,b=row['source_length'],row['target_positions']
            assert row['input_length']==size+2 and b==end-start+1
            assert row['visible_edges']==a*a+a*b+b*(b+1)//2
            assert all(max(mod.reachable(row['allow_attention'],i))<=i for i in range(a,a+b))
            assert all(max(mod.reachable(row['allow_attention'],i))<a for i in range(a))
            layouts+=1
triple={**case,'tokens':['a','b','c','d','e','f'],'spans':[[0,1],[2,3],[4,5]],'generation_order':[2,0,1]}
assert len(mod.inspect(triple)['all_orders'])==6
longer={**case,'tokens':['小雨','把','漂亮','红球','放进','箱子','里'],'spans':[[2,4],[5,7]],'generation_order':[1,0]}
assert mod.layout(longer)['source']==report['layout']['source']
assert mod.layout(longer)['position_1'][:5]==report['layout']['position_1'][:5]

negative=[]
for name,change in [('overlap',{'spans':[[2,4],[3,5]]}),('empty_span',{'spans':[[2,2],[4,6]]}),
                    ('boolean_endpoint',{'spans':[[True,3],[4,6]]}),('duplicate_order',{'generation_order':[0,0]}),
                    ('tokens_as_string',{'tokens':'abcdef'}),('zero_probability',{'authored_target_probabilities':[0,.5]}),
                    ('boolean_probability',{'authored_target_probabilities':[True,.5]})]:
    try:mod.inspect({**case,**change})
    except ValueError:negative.append(name)
    else:raise AssertionError(name)

data=read(R/'research/small-lm-project-public-intake-v1/study-material.json')
assert [data['statistics'][k]['documents'] for k in ['train-retain','validation','test']]==[15902,4098,2000]
revision='f54c09fd23315a6f9c86f9dc80f725de7d8f9c64';assert revision in (R/'labs/121-small-lm-project/source-lock-v1.json').read_text(encoding='utf-8')
design=(L/'RESEARCH-DESIGN-V1.md').read_text(encoding='utf-8');assert revision in design
parameters=262*128+256*128+64*128+4*(12*128**2+13*128)+2*128
assert parameters==867840 and 16*parameters==13885440
assert 2*32==4*2*8==64 and 2000*64==128000 and 6*256*2==3072

parent=Path(tempfile.gettempdir()).resolve();temp=Path(tempfile.mkdtemp(prefix='llm-glm-layout-')).resolve()
assert temp.is_relative_to(parent) and temp!=parent
cli=[]
try:
    folder=temp/'填空实验';folder.mkdir()
    for name in ['inspect_layout.py','case-v1.json']:(folder/name).write_bytes((L/name).read_bytes())
    def run(label,args,expected):
        result=subprocess.run([sys.executable,'-B','-X','utf8',str(folder/'inspect_layout.py'),*args],cwd=temp,capture_output=True,text=True,encoding='utf-8',timeout=30)
        cli.append({'label':label,'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr});assert result.returncode==expected,cli[-1]
    run('outside_default',['--out','default'],0);assert read(temp/'default/report.json')==report
    (O/'outside-report.json').write_bytes((temp/'default/report.json').read_bytes());digest=sha(temp/'default/report.json')
    run('existing_output_refused',['--out','default'],2);assert sha(temp/'default/report.json')==digest
    reverse=copy.deepcopy(case);reverse['generation_order']=[0,1];p=temp/'reverse.json';p.write_bytes(json.dumps(reverse).encode())
    run('reversed_order',['--case',str(p),'--out','reverse'],0)
    reversed_report=read(temp/'reverse/report.json');assert reversed_report['layout']['inputs'][5:]==['<sop>','红球','<sop>','箱子','里']
    assert reversed_report['layout']['target_positions']==5 and reversed_report['layout']['visible_edges']==65
    (O/'reversed-report.json').write_bytes((temp/'reverse/report.json').read_bytes())
    p=temp/'duplicate.json';p.write_bytes(b'{"schema":1,"schema":2}')
    run('duplicate_json_refused',['--case',str(p),'--out','duplicate'],1);assert not (temp/'duplicate').exists()
finally:
    resolved=temp.resolve();assert resolved==temp and resolved.is_relative_to(parent) and resolved.name.startswith('llm-glm-layout-');shutil.rmtree(resolved)
result={'passed':True,'scope':'same-author fixed-source identities and finite CPU mechanics, not independent review or model results',
 'cached_identity_records':len(identities),'unique_cached_files':len(set(identities)),'canonical_layout':True,'single_span_layouts':layouts,
 'three_span_orders':6,'hidden_length_context_pair':True,'negative_cases':negative,'outside_cli_runs':cli,'temporary_cleaned':not temp.exists(),
 'original_v1_numerics_unchanged_in_v2':True,'planned_parameters':parameters,'planned_training_runs':6,'planned_generations':3072,
 'model_forwards':0,'training_updates':0,'gpu_runs':0}
(O/'report.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps({k:v for k,v in result.items() if k!='outside_cli_runs'},ensure_ascii=False))
