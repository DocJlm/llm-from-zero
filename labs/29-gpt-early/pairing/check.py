"""Recompute both sets of results from saved seven-way scores. Standard library only."""
import argparse
from collections import Counter, defaultdict
from itertools import permutations
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pairs import BASE, HERE, SEEDS, encode, f, groups, inventory, read, sha

RULES = [(a,b) for a in range(1,7) for b in range(7)]


def winner(scores):
    if len(scores) != 7 or not all(map(math.isfinite,scores)) or scores.count(max(scores)) != 1:
        raise ValueError('Expected seven finite scores and one maximum')
    return scores.index(max(scores))


def decode(ids):
    assert len(ids) in (5,9)
    x,y = ids[:-1:2], [n-7 for n in ids[1:-1:2]]
    assert all(n in range(7) for n in [*x,*y,ids[-1]])
    assert len(set(x+[ids[-1]])) == len(x)+1 and len(set(y)) == len(y)
    return list(zip(x,y))


def solve(pairs):
    return [rule for rule in RULES if all(f(rule,x) == y for x,y in pairs)]


def original(plan):
    counts, partitions, changed = Counter(), Counter(), {}
    prompts = {}
    for seed in SEEDS:
        base = BASE/'reference'/str(seed)
        assert sha(base/'scores.json') == read(base/'receipt.json')['scores_sha256']
        old = {}
        for mode,k,split,a,b,q,ids,y,scores in read(base/'scores.json'):
            if split!='test' or k not in (2,4):
                continue
            assert [a,b] in plan['test'] and q==ids[-1] and y==f((a,b),q)
            xs=plan['support_by_query'][q][:k]
            ys=[f((a,b),x) for x in xs]
            if mode=='rotate_y':
                ys=ys[1:]+ys[:1]
            elif mode=='reverse':
                xs,ys=xs[::-1],ys[::-1]
            else:
                assert mode=='clean'
            pairs=decode(ids)
            assert pairs==list(zip(xs,ys))
            possibilities=solve(pairs)
            prediction=winner(scores)
            assert (mode,k,a,b,q) not in old
            old[mode,k,a,b,q]=prediction
            if k==2:
                prompts[seed,tuple(ids)]=scores
            if mode!='rotate_y':
                assert possibilities==[(a,b)]
            elif k==4:
                assert not possibilities
                counts['four_without_rule']+=1
            else:
                # Fit the unique alternative independently using modular arithmetic.
                other=((-a)%7,(b+a*sum(xs))%7)
                assert possibilities==[other]
                label=f(other,q)
                assert (label==y)==((2*q-sum(xs))%7==0)
                if seed==SEEDS[0]:
                    bucket,=[s for s in ('train','validation','test') if list(other) in plan[s]]
                    partitions[bucket]+=1
                if label==y:
                    category='both' if prediction==y else 'shared_miss'
                elif prediction==y:
                    category='old_only'
                elif prediction==label:
                    category='new_only'
                else:
                    category='neither'
                counts[category]+=1
        assert len(old)==252
        for k in [2,4]:
            for mode in ['clean','reverse','rotate_y']:
                key=mode+str(k)
                hits,flips=changed.get(key,[0,0])
                for a,b in plan['test']:
                    for q in range(7):
                        pred=old[mode,k,a,b,q]
                        hits+=pred==f((a,b),q)
                        flips+=pred!=old['clean',k,a,b,q]
                changed[key]=[hits,flips]
    return dict(categories=counts,alternative_split=partitions,hits_and_flips=changed),prompts


def aggregate(predictions):
    groups_by_target=defaultdict(Counter)
    for row, choices,seed in predictions:
        a,b=row['targets']
        kind='same' if a==b else 'different'
        keys=[kind,kind+'/seed'+str(seed),kind+('/original' if row['original_support'] else '/additional')]
        shown={y for _,y in decode(row['ids'][0])}
        for key in keys:
            c=groups_by_target[key]
            c['order_changes']+=int(choices[0]!=choices[2])+int(choices[1]!=choices[3])
            for first,second in [choices[:2],choices[2:]]:
                c['pairs']+=1
                c['both']+=int(first==a and second==b)
                c['a_only']+=int(first==a and second!=b)
                c['b_only']+=int(first!=a and second==b)
                c['miss']+=int(first!=a and second!=b)
                c['swap_changes']+=int(first!=second)
                c['shown_predictions']+=int(first in shown)+int(second in shown)
    for c in groups_by_target.values():
        assert c['pairs']==sum(c[k] for k in ('both','a_only','b_only','miss'))
        c['predictions']=2*c['pairs']
        c['hits']=2*c['both']+c['a_only']+c['b_only']
    assert groups_by_target['different']['pairs']==360 and groups_by_target['same']['pairs']==90
    return dict(groups_by_target)


def check(path):
    assert encode(inventory())==(HERE/'plan.json').read_bytes()
    data=read(path)
    assert data['plan']==sha(HERE/'plan.json') and data['protocol']==sha(HERE/'pairs.py')
    assert data['runner']==sha(HERE/'predict.py')
    assert data['model_sources']=={n:sha(BASE/n) for n in ('fit.py','protocol.py')}
    spec=read(BASE/'frozen/plan.json')
    old, known=original(spec)
    rows=list(groups(spec))
    for r in rows:
        r['original_support']=set(spec['support_by_query'][r['query']][:2])==set(r['support'])
    assert [j+1 for j,r in enumerate(rows) if r['original_support']]==read(HERE/'plan.json')['original_support_ids']
    assert data['ids']==[i for r in rows for i in r['ids']]
    # Reverse the construction: find partners by solving all swapped pairs for each test task.
    expected=set()
    for a,b in spec['test']:
        for u,v in permutations(range(7),2):
            rule,=solve([(u,f((a,b),v)),(v,f((a,b),u))])
            if list(rule) in spec['test']:
                for q in set(range(7))-{u,v}:
                    expected.add((u,7+f((a,b),u),v,7+f((a,b),v),q))
    assert expected==set(map(tuple,data['ids'])) and len(expected)==180
    assert [row['seed'] for row in data['results']]==list(SEEDS)
    browser=[dict(rules=r['rules'],support=r['support'],q=r['query'],predictions=[]) for r in rows]
    trials=[]
    repeated=0
    for run in data['results']:
        seed=run['seed']
        assert run['before']==run['after']
        if data['original_checkpoints']:
            receipt=read(BASE/'reference'/str(seed)/'receipt.json')
            assert run['checkpoint']==receipt['checkpoint_sha256'] and run['before']==receipt['after']
        assert len(run['logits'])==len(data['ids'])
        for j,row in enumerate(rows):
            answers=[]
            for side,ids in enumerate(row['ids']):
                assert solve(decode(ids))==[row['rules'][side%2]]
                prediction=winner(run['logits'][4*j+side])
                previous=known.get((seed,tuple(ids)))
                assert bool(previous)==row['original_support']
                if previous:
                    repeated+=1
                    if data['original_checkpoints']:
                        assert prediction==winner(previous)
                answers.append(prediction)
            trials.append((row,answers,seed))
            browser[j]['predictions'].append(answers)
    assert repeated==100
    return dict(original=old,paired=aggregate(trials),overlap_predictions=repeated),dict(seeds=SEEDS,groups=browser)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scores',type=Path,nargs='?',default=HERE/'observed.json')
    args=parser.parse_args()
    result,_=check(args.scores)
    if args.scores.resolve()==(HERE/'observed.json').resolve():
        assert sha(args.scores)=='d397d9a033874cd2102d83ebc3d74b7cc2f03e9f0301ea116ce78e83fb128bb4'
        assert encode(result)==(HERE/'summary.json').read_bytes()
    print('Original: 2, 4',dict(result['original']['categories']))
    for name,c in sorted(result['paired'].items()):
        print(name, 'pairs', c['pairs'], 'both', c['both'], 'A only', c['a_only'], 'B only', c['b_only'],
              'miss', c['miss'], 'swap changes', c['swap_changes'], 'order changes', c['order_changes'],
              'shown predictions', c['shown_predictions'], '/', c['predictions'])
