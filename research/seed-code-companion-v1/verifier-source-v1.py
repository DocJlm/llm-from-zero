"""Independent coefficient-based verification; never imports producer modules."""
import argparse,ast,hashlib,json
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
    mech=read(folder/'mechanisms.json');assert mech['character_split_pairs']==506 and mech['mask_three_position_cases']==80
    for r in mech['fim_examples']:
        assert r['prefix']+r['middle']+r['suffix']==r['source']
        assert r['prompt']=='<[fim-suffix]>'+r['suffix']+'<[fim-prefix]>'+r['prefix']+'<[fim-middle]>'
    for e in mech['edits']:
        assert e['operations']==2 and e['endpoint_distance']==0 and e['trace'][-1]['after']==e['initial']
    a=mech['mae_example'];errors=[abs(t-p) for t,p in zip(a['truth'],a['prediction'])];assert sum(errors)/10==a['sample_mean']==.4
    assert a['mean_over_observed_two_classes']==2 and a['eleven_class_mean'] is None
    assert [x['total_ms'] for x in mech['costs']]==[50,178] and [x['ar_total_ms'] for x in mech['costs']]==[146,146]
    assert all(not x['measured'] for x in mech['costs'])
    return {'status':'passed','records':704,'correct':352,'groups':88,'files':7,'source_files':11,'strategies':4,'independent_method':'AST polynomial coefficients and direct reference arithmetic; producer modules not imported'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);args=p.parse_args();print(json.dumps(verify(args.output),ensure_ascii=False,indent=2))
