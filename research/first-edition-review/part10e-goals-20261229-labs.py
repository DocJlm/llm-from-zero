"""Recompute the old Lab54 token losses and replay Lab57 from validation to held-out rows."""
from fractions import Fraction as F
from importlib.util import module_from_spec,spec_from_file_location
from io import BytesIO
from itertools import product
from pathlib import Path
import json
import math
import sys
import torch
from part10_examples import inputs,examples,finish,ROOT,SHA

SELF=Path(__file__).resolve()
PAGES={1009:ROOT/'docs/zh-cn/course/10-finetuning/combining-adapted-models.md',1010:ROOT/'docs/zh-cn/course/10-finetuning/checking-retained-abilities.md'}
WIDGET='docs/.vitepress/theme/data/retained-scores.json'
SOURCE='labs/57-model-merging/'
OLD='labs/30-first-lm-training/'
SFT='labs/54-small-sft/'
BASE=OLD+'outputs/formal-20260920/'
COMPARE=SFT+'outputs/comparison-v2/'
ARCHIVE=SOURCE+'results/reference-v1/'
names=['original_Lab30_step60','shared_expanded_step0','selected_full_sequence','selected_assistant_only']


def count_differences(previous,current):
    diffs=[a-b for a,b in zip(current,previous,strict=True)]
    return dict(before=math.fsum(previous)/len(diffs),after=math.fsum(current)/len(diffs),
                better=sum(d < -1e-12 for d in diffs),worse=sum(d > 1e-12 for d in diffs),
                same=sum(abs(d)<=1e-12 for d in diffs),count=len(diffs))


def old_tasks(files):
    sys.path.insert(0,str(ROOT/SFT))
    import verify_saved as check
    forward,_=check.load_inherited_forward()
    notes=[json.loads(line) for line in files[OLD+'data/notes.jsonl'].splitlines() if line]
    models=[torch.load(BytesIO(files[path]),map_location='cpu',weights_only=True) for path in
            [BASE+'best-for-generation.pt',*[COMPARE+k+'.pt' for k in names[1:]]]]
    vocab=json.loads(files[BASE+'vocabulary.json'])
    assert len(vocab)==283 and all(m['vocabulary'][:283]==vocab for m in models)
    index={s:i for i,s in enumerate(vocab)}
    ref=json.loads(files[COMPARE+'report.json'])
    records=[]
    for split in ['train','validation','test']:
        rows=[r for r in notes if r['split']==split]
        assert len({r['id'] for r in rows})==len(rows)
        all_rows=[]
        for row in rows:
            ids=[2]+[index.get(c,1) for c in row['text']]+[3]
            losses=[[] for _ in names]
            for left in range(0,len(ids)-1,32):
                chunk=ids[left:left+33]
                x=torch.tensor([chunk[:-1]])
                for i,m in enumerate(models):
                    z=forward(x,m['model'],m['model_config'])[0]
                    scores=-z.log_softmax(-1).gather(1,torch.tensor(chunk[1:])[:,None])[:,0]
                    losses[i].extend(scores.tolist())
            assert all(len(v)==len(ids)-1 for v in losses)
            all_rows.append(losses)
        merged=[sum(values,[]) for values in zip(*all_rows)]
        for name,loss in zip(names,merged):
            old=ref['old_domain_probe']['models'][name][split]
            assert len(loss)==old['targets'] and abs(math.fsum(loss)-old['nll_sum'])<1e-9
        for start,stop in [(0,1),(1,2),(1,3)]:
            overall=count_differences(merged[start],merged[stop])
            docs=[dict(id=r['id'],**count_differences(item[start],item[stop])) for r,item in zip(rows,all_rows)]
            assert all(sum(r[k] for r in docs)==overall[k] for k in ['better','worse','same','count'])
            records.append(dict(split=split,start=start,stop=stop,docs=docs,**overall))
    return records


def merging(files):
    sys.path.insert(0,str(ROOT/SOURCE))
    spec=spec_from_file_location('merge_protocol',ROOT/SOURCE/'protocol.py')
    protocol=module_from_spec(spec)
    spec.loader.exec_module(protocol)
    choice=files[ARCHIVE+'validation/selection.json']
    assert choice==files[ARCHIVE+'holdout/selection.json']
    s=json.loads(choice)
    assert all(SHA(files[SOURCE+item['name']])==item['sha256'] for item in s['source_identities'])
    protocol.validate_selection(s)
    options=s['selection']['choices']
    val={v['candidate_id']:v['scores'] for v in s['validation_evaluations']}
    assert len(options)==17 and len(val)==25
    cand=[]
    for item in options:
        key=item['candidate_id']
        rows=val[item['validation_score_alias']]
        counts=[]
        for role in ('target','retention'):
            group=rows[role]['rows']
            assert len(group)==16 and len({p['id'] for p in group})==16
            count=sum(x['prediction']==x['label'] for x in group)
            assert count==rows[role]['correct']
            counts.append(count)
        assert F(item['target_macro_accuracy'])==F(counts[0],16)
        assert F(item['retention_accuracy'])==F(counts[1],16)
        assert item['eligible']==(counts[1]>=14)
        cand.append([key,*counts])
    eligible=[c for c in cand if c[2]>=14]
    leaders=[k for k,t,_ in eligible if t==max(c[1] for c in eligible)]
    assert len(eligible)==4 and leaders==['ties-keep1of3-lambda1of2','ties-keep2of3-lambda1of2']
    assert s['selection']['selected_id']==leaders[0]
    cards=[]
    for keep,k in [(3,'1of3'),(6,'2of3'),(9,'1')]:
        masks=[]
        for delta in s['source_deltas']:
            values=list(map(F,delta))
            chosen=sorted(range(9),key=lambda i:(-abs(values[i]),i))[:keep]
            masks.append([n if i in chosen else F(0) for i,n in enumerate(values)])
        for factor in [F(1,2),F(1)]:
            label='ties-keep'+k+'-lambda'+('1' if factor==1 else '1of2')
            model=s['candidate_models'][label]
            trace=model['recipe']['trace']
            assert [[str(w) for w in row] for row in masks]==trace['trimmed_deltas']
            cols=[]
            for i,t in enumerate(zip(*masks)):
                mass=sum(t)
                accepted=[v for v in t if v*mass>0]
                value=sum(accepted,F(0))/len(accepted) if accepted else F(0)
                b=F(s['candidate_models']['base']['parameters'][i])
                assert [str(mass),len(accepted),str(value)]==[trace['columns'][i][j] for j in ('mass','denominator','result')]
                assert str(b+factor*value)==model['parameters'][i]
                cols.append(dict(values=list(map(str,t)),mass=str(mass),n=len(accepted),delta=str(value),
                                 base=str(b),weight=model['parameters'][i]))
            score=val[label]
            cards.append(dict(key=label,keep=keep,scale=str(factor),cols=cols,target=score['target']['correct'],
                              retained=score['retention']['correct'],ce=score['target']['mean_cross_entropy']))
    a,b=leaders
    assert sum(x!=y for x,y in zip(s['candidate_models'][a]['parameters'],s['candidate_models'][b]['parameters']))==5
    for k in ('target','retention'):
        assert [(v['id'],v['prediction']) for v in val[a][k]['rows']]==[(v['id'],v['prediction']) for v in val[b][k]['rows']]
    gate=files[ARCHIVE+'holdout/started.json']
    held=files[ARCHIVE+'holdout/holdout.json']
    h=json.loads(held)
    assert h['selection_sha256']==SHA(choice) and h['gate_sha256']==SHA(gate)
    protocol.compare(protocol.holdout_payload(s,json.loads(gate),SHA(gate),SHA(choice)),h)
    assert h['selected_id']==a and len(h['results'])==12
    counts=[[row['comparison_name'],row['scores']['target']['correct'],row['scores']['retention']['correct']] for row in h['results']]
    assert [(x,y) for _,x,y in counts]==[(11,16),(14,9),(10,15),(6,1),(15,9),(14,9),(10,5),(15,9),(9,8),(15,10),(15,10),(13,14)]
    for field in ('selected_id','selected_state_sha256','selection_sha256'):
        bad=json.loads(gate)
        bad[field]='other'
        try: protocol.holdout_payload(s,bad,SHA(gate),SHA(choice))
        except ValueError: pass
        else: raise AssertionError(field)
    return cards,dict(validation=cand,choice=SHA(choice),held=SHA(held),leaders=leaders,counts=counts)


def scalar():
    z=[]
    for mask in product([0,1],repeat=3):
        y=F(4,3)*sum(b*t for b,t in zip(mask,[2,-2,-3]))
        prob=F(3,4)**sum(mask)*F(1,4)**(3-sum(mask))
        z.append((prob,y))
    assert sum(p for p,y in z)==1 and sum(p*y for p,y in z)==-3
    assert sum(p*(y+3)**2 for p,y in z)==F(17,3)
    assert [sum(v)/4 for v in zip([0,0],[4,0],[0,4],[1,3])]==[1.25,1.75]
    # Same marginal counts 8/12 and 7/12, all possible paired tables.
    tables=[]
    for both in range(13):
        row=[both,8-both,7-both,both-3]
        if min(row)>=0: tables.append(row)
    assert len(tables)==5 and tables[2]==[5,3,2,2]
    for i in range(301):
        a=F(i,300)
        u,v=[-F(1,10)*((1-a)*n+a*o) for n,o in zip([1,-2],[-3,1])]
        assert u-2*v==a-F(1,2) and -3*u+v==F(1,2)-F(3,2)*a
        assert (u-2*v<0 and -3*u+v<0)==(100<i<150)
    return dict(variance='17/3',paired=tables,mixtures=301)


def inspect(k,i,s,lines):
    if k==1009:
        avg=s['average_parameters']
        assert lines==['(Fraction(5, 1),)']
        assert avg([[13,-2,9],[9,1,5]])==(11,F(-1,2),7)
        for invalid in ([],[[]],[[1],[1,2]]):
            try: avg(invalid)
            except ValueError: pass
            else: raise AssertionError(invalid)
    elif i==0:
        assert [s[k] for k in ('ob','oa','on','nb','na','nn')]==[8,7,12,1,4,4]
        assert lines[-1].endswith('0.625')
    else:
        assert s['g']==[0.,-1.25] and s['update']==[0.,.125]
        assert s['dot'](s['g_new'],s['update'])==-.25 and s['dot'](s['g_old'],s['update'])==.125


def main():
    files=inputs([OLD.rstrip('/'),SFT.rstrip('/'),SOURCE.rstrip('/')])
    torch.set_num_threads(1)
    with torch.no_grad():
        probe=old_tasks(files)
    cards,details=merging(files)
    runs=examples(PAGES,inspect)
    assert len(runs)==3
    print('entries',[(r['count'],r['better']) for r in probe],details['leaders'])
    finish(SELF,PAGES,WIDGET,dict(cards=cards,probe=probe,original=SHA(files[COMPARE+'report.json'])),
           runs,merge=details,arithmetic=scalar())


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    main()
