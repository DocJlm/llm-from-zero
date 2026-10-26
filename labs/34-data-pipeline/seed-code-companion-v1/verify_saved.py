"""Independent coefficient-based verification; never imports producer modules."""
import argparse,ast,hashlib,json
from functools import lru_cache
from pathlib import Path
def digest(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def jsonl(p):return [json.loads(s) for s in p.read_text('utf8').splitlines()]
def coefficients(n):
    if isinstance(n,ast.Constant):assert type(n.value) is int;return [n.value,0,0]
    if isinstance(n,ast.Name):assert n.id in ('x','value');return [0,1,0]
    if isinstance(n,ast.UnaryOp):
        v=coefficients(n.operand);assert isinstance(n.op,(ast.UAdd,ast.USub));return [-x for x in v] if isinstance(n.op,ast.USub) else v
    assert isinstance(n,ast.BinOp)
    a,b=coefficients(n.left),coefficients(n.right)
    if isinstance(n.op,ast.Add):return [x+y for x,y in zip(a,b)]
    if isinstance(n.op,ast.Sub):return [x-y for x,y in zip(a,b)]
    assert isinstance(n.op,ast.Mult);out=[0]*5
    for i,x in enumerate(a):
        for j,y in enumerate(b):out[i+j]+=x*y
    assert out[3:]==[0,0];return out[:3]
def metrics(rows,ids):
    n=len(rows);truth={r['id'] for r in rows if r['score']['all_points']};pool={r['id'] for r in rows};k=ids&pool
    good=len(k&truth);bad=len(k-truth);dropped=len(truth-k)
    return {'total':n,'known_correct':len(truth),'known_wrong':n-len(truth),'retained':len(k),'retained_correct':good,'retained_wrong':bad,'dropped_correct':dropped,'false_keep_rate':bad/(n-len(truth)) if n-len(truth) else None,'false_drop_rate':dropped/len(truth) if truth else None,'correct_fraction_retained':good/len(k) if k else None,'groups_total':len({r['group'] for r in rows}),'groups_with_correct_retained':len({r['group'] for r in rows if r['id'] in k&truth}),'unprocessed':0}
def verify(folder):
    folder=Path(folder);manifest=read(folder/'manifest.json')
    expected={'inputs.jsonl','targets.jsonl','groups.json','details.jsonl','report.json','mechanisms.json'}
    assert set(manifest)==expected
    assert {p.name for p in folder.iterdir()}==expected|{'manifest.json'}
    for name,row in manifest.items():
        b=(folder/name).read_bytes();assert digest(b)==row['sha256'] and len(b)==row['bytes']
    report=read(folder/'report.json');root=Path(__file__).resolve().parent
    names={'data.py','scoring.py','mechanisms.py','run.py','verify_saved.py','test_cases.py','fixtures.json','README.md','SOURCES.md','LICENSE.md','EXPERIMENT_DESIGN.md'}
    assert set(report['source_sha256'])==names
    for name,sha in report['source_sha256'].items():assert digest((root/name).read_bytes())==sha,name
    inputs=jsonl(folder/'inputs.jsonl');targets=jsonl(folder/'targets.jsonl');details=jsonl(folder/'details.jsonl');groups=read(folder/'groups.json')
    assert len(inputs)==len(targets)==len(details)==704 and len(groups)==88
    target={x['id']:x for x in targets};assert len(target)==704
    seen=set();correct=0;codes={};group_split={};semantic=set()
    for r,t,d in zip(inputs,targets,details):
        assert r['id']==t['id']==d['id'] and r['id'] not in seen;seen.add(r['id'])
        assert set(r)=={'id','group','split','style','requirement','code'}
        assert all(d[k]==v for k,v in r.items())
        a,b=r['requirement']['multiplier'],r['requirement']['offset'];assert a in [-4,-3,-2,-1,1,2,3,4] and b in range(-10,11,2)
        semantic.add((a,b));group=digest(f'affine-v1:{a}:{b}'.encode())[:16];assert r['group']==group
        assert r['split']==('train' if b<=4 else 'validation' if b==6 else 'test')
        assert group_split.setdefault(group,r['split'])==r['split']
        assert codes.setdefault(r['code'],group)==group
        identity=json.dumps({'requirement':[a,b],'code':r['code']},ensure_ascii=False,sort_keys=True,separators=(',',':'))
        assert digest(identity.encode('utf8'))[:24]==r['id']
        tree=ast.parse(r['code']);assert len(tree.body)==1 and isinstance(tree.body[0],ast.FunctionDef)
        ret=tree.body[0].body[-1];assert isinstance(ret,ast.Return)
        c=coefficients(ret.value);assert c[1]==a and c[2]==0 and c[0] in [b,b+1]
        expected=[a*x+b for x in range(-3,4)];actual=[c[0]+c[1]*x+c[2]*x*x for x in range(-3,4)]
        ok=c[0]==b;correct+=ok
        assert t=={'id':r['id'],'expected_values':expected,'authored_correct':ok}
        assert d['score']=={'valid_contract':True,'values':actual,'passed_points':7 if ok else 0,'all_points':ok,'error':None}
        assert d['style_score']=={'compact':3,'documented':9,'renamed':4,'parenthesized':5}[r['style']]
    assert len(semantic)==88 and correct==352
    wanted=[{'group':digest(f'affine-v1:{a}:{b}'.encode())[:16],'a':a,'b':b,'split':'train' if b<=4 else 'validation' if b==6 else 'test'} for a,b in sorted(semantic)]
    assert groups==wanted
    policies={'all':{r['id'] for r in details},'style_ge7':{r['id'] for r in details if r['style']=='documented'},'contract_oracle':{r['id'] for r in details if r['score']['all_points']},'matched_hash_sample':set()}
    for split in ('train','validation','test'):
        rows=[r for r in details if r['split']==split];order=sorted(rows,key=lambda r:digest(('seed-code-random-v1:'+r['id']).encode()))
        policies['matched_hash_sample'].update(r['id'] for r in order[:len(rows)//4])
    for r in details:assert r['retained_by']=={n:r['id'] in ids for n,ids in policies.items()}
    for name,ids in policies.items():
        x=report['strategies'][name];assert x['all']==metrics(details,ids)
        for split in ('train','validation','test'):assert x['splits'][split]==metrics([r for r in details if r['split']==split],ids)
        for style in ('compact','documented','renamed','parenthesized'):assert x['styles'][style]==metrics([r for r in details if r['style']==style],ids)
    assert report['inputs']==704 and report['semantic_groups']==88 and report['syntax_and_contract_valid']==704
    assert report['teacher_model_calls']==report['neural_training_runs']==report['hardware_speed_measurements']==0
    mech=read(folder/'mechanisms.json');fixture=read(root/'fixtures.json');assert mech['character_split_pairs']==sum((len(s)+1)*(len(s)+2)//2 for s in fixture['fim_strings'])==506 and mech['mask_three_position_cases']==80
    assert len(mech['fim_examples'])==len(fixture['fim_strings'])
    for r,source in zip(mech['fim_examples'],fixture['fim_strings']):
        assert r['source']==source
        assert r['prefix']+r['middle']+r['suffix']==r['source']
        assert r['prompt']=='<[fim-suffix]>'+r['suffix']+'<[fim-prefix]>'+r['prefix']+'<[fim-middle]>'
    @lru_cache(None)
    def dist(a,b):
        if not a:return len(b)
        if not b:return len(a)
        return min(dist(a[1:],b)+1,dist(a,b[1:])+1,dist(a[1:],b[1:])+(a[0]!=b[0]))
    assert len(mech['edits'])==len(fixture['edit_cases'])
    for e,case in zip(mech['edits'],fixture['edit_cases']):
        assert e['initial']==case['initial'] and len(e['trace'])==len(case['operations'])
        state=list(case['initial'])
        for trace,op in zip(e['trace'],case['operations']):
            assert trace['before']==''.join(state) and trace['operation']==op
            if op['kind']=='insert':state.insert(op['position'],op['text'])
            elif op['kind']=='delete':assert state.pop(op['position'])==op['text']
            else:state[op['position']]=op['text']
            assert trace['after']==''.join(state) and trace['distance_from_start']==dist(case['initial'],''.join(state))
        assert e['operations']==2 and e['endpoint_distance']==0 and e['trace'][-1]['after']==e['initial']
    a=mech['mae_example'];errors=[abs(t-p) for t,p in zip(a['truth'],a['prediction'])];assert sum(errors)/10==a['sample_mean']==.4
    per_class=[sum(abs(t-p) for t,p in zip(a['truth'],a['prediction']) if t==cls)/a['truth'].count(cls) for cls in set(a['truth'])]
    assert a['mean_over_observed_two_classes']==sum(per_class)/len(per_class)==2 and a['eleven_class_mean'] is None
    z=mech['same_mae'];assert z['truth']==[4,6] and z['predictions']==[[5,5],[3,7]] and z['inclusive_threshold']==5
    assert z['mae']==[sum(abs(t-p) for t,p in zip(z['truth'],r))/2 for r in z['predictions']]
    assert z['decision_errors']==[sum((t>=5)!=(p>=5) for t,p in zip(z['truth'],r)) for r in z['predictions']]
    z=mech['reciprocal_distance'];assert z['trajectory']==['ab','ab','ac'] and z['zero_pairs']==sum(a==b for a in z['trajectory'] for b in z['trajectory'])==5 and z['pairs']==9 and z['mean_reciprocal'] is None
    assert len(mech['costs'])==len(fixture['cost_cases'])
    for x,cost in zip(mech['costs'],fixture['cost_cases']):
        assert x['assumptions']==cost
        n,b,k=cost['output_positions'],cost['block_size'],cost['rounds'];generation=(n//b)*k*cost['ms_per_round'];total=generation+cost['prefill_ms']+cost['verification_ms'];ar=n*cost['ar_ms_per_position']+cost['prefill_ms']+cost['verification_ms']
        assert x=={'assumptions':cost,'generation_ms':generation,'total_ms':total,'ar_total_ms':ar,'relative_end_to_end':ar/total,'predicted_positions':n*k,'final_positions':n,'measured':False}
    return {'status':'passed','records':704,'correct':352,'groups':88,'files':7,'source_files':11,'strategies':4,'independent_method':'AST polynomial coefficients and direct reference arithmetic; producer modules not imported'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);args=p.parse_args();print(json.dumps(verify(args.output),ensure_ascii=False,indent=2))
