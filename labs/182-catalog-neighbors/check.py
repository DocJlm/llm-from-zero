"""Recompute all threshold transitions independently using integer bit masks."""
from fractions import Fraction
import json
from pathlib import Path
from run import compare

data=json.loads(Path(__file__).with_name('cards.json').read_bytes())
train=data['training']
test=data['evaluation']
words=sorted({word for row in train+test for word in row['words']})
masks={row['id']:sum(1<<words.index(word) for word in set(row['words'])) for row in train+test}
assert len(masks)==len(train)+len(test)
scores={}
for eid in (e['id'] for e in test):
    scores[eid]={}
    for t in train:
        a,b=masks[eid],masks[t['id']]
        scores[eid][t['id']]=Fraction((a&b).bit_count(),(a|b).bit_count())
boundaries=sorted({Fraction(0),Fraction(1),*(s for row in scores.values() for s in row.values())})
points=sorted(set(boundaries)|{(a+b)/2 for a,b in zip(boundaries,boundaries[1:])})
shelves={row['id']:row['shelf'] for row in train}
out=[]
for q in points:
    result=compare(data,q)
    removed=set()
    for tid in shelves:
        if max(values[tid] for values in scores.values())>=q:
            removed.add(tid)
    assert sorted(removed)==result['removed']
    for row in result['cards']:
        values=scores[row['id']]
        assert row['neighbors']==sorted(tid for tid,value in values.items() if value>=q)
        for phase,available in [('before',set(shelves)),('after',set(shelves)-removed)]:
            best=max((values[t] for t in available),default=None)
            winners=sorted(t for t in available if values[t]==best)
            assert row[phase]==(shelves[winners[0]] if winners else None)
    groups=result['groups']
    for field in ('total','before','after'):
        assert groups['similar'][field]+groups['other'][field]==groups['all'][field]
    out.append(dict(threshold=str(q),removed=len(removed),groups=groups))
print(json.dumps(out,ensure_ascii=False,indent=2))
