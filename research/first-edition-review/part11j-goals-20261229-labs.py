"""Use both classroom functions together. Check all selections and an equal eight-slot comparison."""
from fractions import Fraction as F
from importlib import import_module
from itertools import combinations
from math import comb,prod
from pathlib import Path
import re
from part11_proof import ROOT,COURSE,digest,read,save,sha

SELF=Path(__file__).resolve()
PAGE=COURSE+'test-time-compute.md'
replay=import_module('part11-replay-64-20261229')
METHODS=['plurality','max_outcome','weighted_outcome_sum','step_product']


def fraction(obj):
    return F(obj['n'],obj['d'])


def classroom():
    blocks=re.findall(r'^```python\n(.*?)^```$',(ROOT/PAGE).read_text('utf8'),re.M|re.S)
    assert len(blocks)==2
    scope={'__name__':'__main__'}
    for b in blocks:exec(compile(b,PAGE,'exec'),scope)
    return scope['choose_plurality'],scope['coverage_and_choice'],[sha(b.encode()) for b in blocks]


def key(answer):
    return (F(*answer['value']),answer['unit']) if answer else None


def select(items,method):
    valid=[c for c in items if c['answer']]
    if not valid:return None,None,None
    def score(c):
        return prod(F(v) for v in c['step_scores']) if method=='step_product' else F(c['outcome_score'])
    if method in ('step_product','max_outcome'):
        win=sorted(valid,key=lambda c:(-score(c),c['id']))[0]
        return win['id'],win['answer'],score(win)
    by={}
    for c in valid:
        name=key(c['answer'])
        by[name]=by.get(name,0)+(1 if method=='plurality' else score(c))
    chosen=sorted(by,key=lambda k:(-by[k],k))[0]
    candidates=[c for c in valid if key(c['answer'])==chosen]
    win=sorted(candidates,key=lambda c:(0 if method=='plurality' else -score(c),c['id']))[0]
    return win['id'],win['answer'],by[chosen]


def check(f,r,choose,coverage):
    summary={}
    rows=selections=0
    for pool in f['pools']:
        name=pool['id']
        items=pool['candidates']
        gold=key(f['evaluation_only']['gold_answers'][name])
        saved={tuple(row['ids']):row for row in r['pools'][name]['rows']}
        assert len(saved)==33 and len(items)==6
        hits=sum(key(c['answer'])==gold for c in items)
        for k in range(7):
            seen,voted=coverage(items,k,gold,choose)
            assert seen==1-F(comb(6-hits,k),comb(6,k))
            if name=='study-time' and k==3:assert (seen,voted)==(F(4,5),F(3,10))
            if k not in (1,3,5,6):continue
            total=[0]*5
            for subset in combinations(items,k):
                row=saved[tuple(c['id'] for c in subset)]
                covered=int(any(key(c['answer'])==gold for c in subset))
                assert row['coverage']==covered
                rows+=1
                total[0]+=covered
                for i,method in enumerate(METHODS,1):
                    ident,answer,score=select(subset,method)
                    actual=row['choices'][method]
                    assert (ident,answer)==(actual['id'],actual['answer'])
                    assert score==(fraction(actual['score']) if actual['score'] else None)
                    assert (key(answer)==gold)==actual['correct']<=covered
                    cost=actual['cost']
                    assert cost['candidate_slots']==cost['generation_calls']==k
                    assert cost['verifier_calls']==(0 if i==1 else sum(c['answer'] is not None for c in subset))
                    for kind,side in [('generation','input'),('generation','output'),('verifier','input')]:
                        assert cost[f'toy_{kind}_{side}_positions']==sum(len(x[side]) for x in cost['calls'] if x['kind']==kind)
                    total[i]+=actual['correct']
                    selections+=1
            rates=[F(n,comb(6,k)) for n in total]
            assert rates[:2]==[seen,voted]
            summary.setdefault(k,[]).append(rates)
    macro=[]
    for rec in r['macro_by_k']:
        rates=[sum(values)/3 for values in zip(*summary[rec['k']],strict=True)]
        assert rates==[fraction(rec['coverage']),*[fraction(rec['methods'][m]) for m in METHODS]]
        macro.append([rec['k'],*map(str,rates)])
    for k in [-1,7,False,1.0]:
        try:coverage(items,k,gold,choose)
        except ValueError:continue
        raise AssertionError(k)
    assert (rows,selections)==(99,396)
    return dict(subsets=rows,selections=selections,macro=macro)


def allocations(f,r):
    result=[]
    for budget in [6,8]:
        for mode in ['even','hint','swapped']:
            pilot=0 if mode=='even' else 2
            pair=[budget//2]*2 if not pilot else [1,budget-3]
            if mode=='swapped':pair.reverse()
            rates=[]
            for pool,k in zip(f['pools'][1:],pair,strict=True):
                gold=key(f['evaluation_only']['gold_answers'][pool['id']])
                correct=sum(key(select(subset,'max_outcome')[1])==gold for subset in combinations(pool['candidates'],k))
                rates.append(F(correct,comb(6,k)))
            mean=sum(rates)/2
            records=[v for v in r['allocation'] if v['solve_allocations']==pair]
            if pair==[4,4]:
                assert not records and mean==F(5,6)
            else:
                saved,=records
                assert saved['declared_total_generation_slots']==budget and fraction(saved['macro_success'])==mean
                assert saved['pilot_cost']['generation_calls']==saved['pilot_cost']['verifier_calls']==pilot
            result.append([budget,mode,pilot,*pair,*map(str,rates),str(mean)])
    return result


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    trace=replay.SELF.with_suffix('.json')
    prior=read(trace)
    assert prior['driver']==digest(replay.SELF) and prior['released']
    with replay.unpack() as (top,archive,sources):
        assert archive==prior['archive'] and sources==prior['sources']
        r=read(top/replay.REF/'report.json')
        f=read(top/replay.LAB/'fixture.json')
        choose,coverage,listing=classroom()
        details=check(f,r,choose,coverage)
        cases=allocations(f,r)
        assert [(x['selected_id'],x['cost']['generation_calls'],x['cost']['verifier_calls']) for x in r['search']]==[('t-a0',4,4),('t-b0',6,6)]
        assert [v['last_correct'] for v in r['revision']['prefixes']]==[0,1,0]
        assert fraction(r['lifecycle']['break_even'])==F(280-120,9-6)==F(160,3)
    save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},archive=archive,sources=sources,replay=digest(trace),
                   cases=cases,listings=listing,**details))
