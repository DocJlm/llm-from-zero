from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write
from lab_archive_20261228 import PIN,source,extract,call,sha,save

SELF=Path(__file__).resolve()
import json
from collections import Counter
from fractions import Fraction
import re

LAB='158-two-counter'
STAGES=['source-v2','score-v3','neural-v2','queue-v2']


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def train(work):
    root=work/'source'
    folder=root/'labs'/LAB
    tests=call(root,'labs/'+LAB+'/test_counter.py',stdlib=True)
    assert tests.strip().endswith('OK'),tests[-240:]
    def phase(out,k,resume=False):
        print(out,k,flush=True)
        args=['--config','configs/diagnostic-sft.json','--data','data-v1','--out',out,'--until',str(k)]
        call(folder,'neural_train_cli.py',*args,*(['--resume'] if resume else []))
        info=read(folder/out/'summary.json')
        assert info['step']==k and info['parameters']==25312
        return info
    allsteps=phase('direct',12)
    part=phase('continued',5)
    tail=phase('continued',12,True)
    assert allsteps['state_hash']==tail['state_hash']
    assert [x['new_updates'] for x in [allsteps,part,tail]]==[12,5,7]
    assert allsteps['best_step']==12
    experiment=json.loads(call(folder,'-c',SAMPLES))
    assert experiment['hash']==allsteps['state_hash']
    items=rows(folder/'data-v1/diagnostic/train/inputs.jsonl')
    assert len(items)==16 and sum(len(x['operations']) for x in items)==134
    # Each pair of TRACE forms uses an opening and closing token, four per step, and five to answer.
    counts=[4*len(x['operations'])+7 if i<2 else 5 for x in items for i in range(4)]
    assert [sum(counts[j::4]) for j in range(4)]==[648,648,80,80]
    picked=[]
    weights=[]
    for row in experiment['steps']:
        indices=row['sample_indices']
        assert len(indices)==4
        picked.extend(indices)
        total=sum(counts[i] for i in indices)
        trace=sum(counts[i] for i in indices if i%4<2)
        assert total==row['target_tokens']
        weights.append([trace,total])
    assert len(picked)==len(set(picked))==48
    long=sum(t for t,n in weights)
    drawn=sum(n for t,n in weights)
    assert drawn==experiment['tokens']
    bybatch=sum(Fraction(t,n) for t,n in weights)/len(weights)
    assert (long,drawn,sum(i%4<2 for i in picked))==(1019,1134,25)
    print('trace examples',sum(i%4<2 for i in picked),'trace tokens',long,drawn,'batch fractions',weights,flush=True)
    return dict(tests=int(re.search(r'Ran (\d+) tests',tests)[1]),checkpoint=experiment,
                stages=[{k:r[k] for k in ('state_hash','step','new_updates','new_backwards','parameters','best_step')} for r in (allsteps,part,tail)],
                validation=allsteps['validation'],steps=weights,forms=[sum(i%4==j for i in picked) for j in range(4)],
                seenTrace=long,seenAll=drawn,meanStepTrace=float(bybatch),poolTrace=str(Fraction(1296,1456)))


SAMPLES="""
import json,torch,numpy,sys
from pathlib import Path
from neural_state import load_state,tree_hash
a,b=[load_state(Path(d)/'checkpoint.pt') for d in ('direct','continued')]
assert tree_hash(a)==tree_hash(b)
print(json.dumps(dict(hash=tree_hash(a),steps=a['history'],tokens=a['training_target_tokens'],
    torch=torch.__version__,numpy=numpy.__version__,python=sys.version.split()[0])))
"""


def prepared(work):
    packs={}
    for name in STAGES:
        k=name.split('-')[0]
        packs[k]=extract(work/k,LAB,LAB+'/two-counter-'+name+'.zip')
    core=work/'source/labs'/LAB
    h=digest(core/'neural-runs/core-v1/continuous/inference.pt')
    assert h==digest(work/'neural/inference.pt')==digest(work/'queue/inference.pt')
    data=work/'source/research/two-counter-run-v1/queue-requests.jsonl'
    assert len(rows(data))==6
    return dict(packs=packs,model=h,requests=digest(data))


def score(work):
    folder=work/'neural'
    inputs=work/'source/labs'/LAB/'data-v1/diagnostic/test/inputs.jsonl'
    args=['--mode','F','--thinking-budget','0','--max-new-tokens','128']
    print('scoring',flush=True)
    call(folder,'neural_infer_cli.py','--model','inference.pt','--inputs',str(inputs),'--out','probe',*args)
    responses=folder/'probe/responses.jsonl'
    def apply(loc,name,extra):
        call(loc,'score_cli.py','--inputs',str(inputs),'--responses',str(responses),'--out',name,*extra,stdlib=True)
        return read(loc/name)
    a=apply(folder,'score.json',args)
    b=apply(work/'score','score.json',args)
    c=apply(work/'score','default.json',[])
    def scope(result):
        return {k:result[k] for k in ('submission_valid','denominator','successes','known_generated_tokens','unmeasured_rows','format_successes','missing')}
    print('F0',scope(a),'U',scope(c),flush=True)
    assert a==b and a['denominator']==8 and a['missing']==0 and a['unmeasured_rows']==0
    assert c['denominator']==8 and c['unmeasured_rows']==8
    return dict(inputs=digest(inputs),responses=digest(responses),annotated=scope(a),default=scope(c),score=digest(folder/'score.json'),
                mismatchErrors=dict(Counter(row['error'] for row in c['details'])))


def queue(work):
    folder=work/'queue'
    inputs=work/'source/research/two-counter-run-v1/queue-requests.jsonl'
    result=[]
    for name,budget in [('partial',7),('partial',None),('whole',None)]:
        print('queue',name,budget,flush=True)
        call(folder,'prefix_queue_cli.py','run','--model','inference.pt','--requests',str(inputs),
             '--out',name,*(['--max-transactions',str(budget)] if budget else []))
        envelope=read(folder/name/'state.json')
        state=envelope['payload']
        canonical=json.dumps(state,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
        assert sha(canonical.encode('utf8'))==envelope['sha256']
        result.append({k:state[k] for k in ('cursor','transactions','logical_cost','runtime_cost')})
    assert result[0]['transactions']==7
    assert result[1]['cursor']==result[2]['cursor']==6
    assert result[1]['logical_cost']==result[2]['logical_cost']
    assert result[1]['runtime_cost']['prefix_recompute_positions']>result[2]['runtime_cost']['prefix_recompute_positions']
    a,b=[rows(folder/name/'responses.jsonl') for name in ('partial','whole')]
    assert len(a)==len(b)==6
    deltas=[]
    def same(x,y):
        if isinstance(x,dict):
            assert x.keys()==y.keys()
            for k in x:same(x[k],y[k])
        elif isinstance(x,list):
            assert len(x)==len(y)
            for u,v in zip(x,y):same(u,v)
        elif type(x) is float:
            assert type(y) is float and abs(x-y)<1e-5
            deltas.append(abs(x-y))
        else:assert x==y,(x,y)
    same(a,b)
    return dict(states=result,floatCount=len(deltas),maxAbs=max(deltas,default=None))


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='double-count-') as tmp:
        work=Path(tmp).resolve()
        result=prepared(work)
        result['training']=train(work)
        result['inference']=score(work)
        result['queue']=queue(work)
    assert not Path(tmp).exists()
    save(SELF,['two-counter'],result)
    print(result['queue'])
