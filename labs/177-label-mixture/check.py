"""Independently expand every validation target and check all candidate scores."""
import json
import math
from fractions import Fraction
from run import HERE,evaluate

domains=json.loads((HERE/'counts.json').read_bytes())['domains']
result=evaluate()
rows=result['rows']
assert len({tuple(r['quarters']) for r in rows})==len(rows)==15
for r in rows:
    weights=r['quarters']
    weighted=[]
    for i,domain in enumerate(domains):
        terms=[]
        for side,counts in domain['validation'].items():
            tallies=[sum(w*d['train'][side][j] for w,d in zip(weights,domains))+4 for j in range(3)]
            probs=[Fraction(x,sum(tallies)) for x in tallies]
            assert sum(probs)==1
            assert all(math.isclose(float(p),v) for p,v in zip(probs,r['probabilities'][side]))
            for j,n in enumerate(counts):
                terms.extend([-math.log(float(probs[j]))]*n)
        nll=math.fsum(terms)/len(terms)
        assert math.isclose(nll,r['domain_nll'][i])
        weighted.extend([nll-result['reference_nll'][i]]*len(terms))
    assert math.isclose(math.fsum(weighted)/len(weighted),r['micro'],abs_tol=1e-12)
    assert math.isclose(math.fsum(r['relative_nll'])/3,r['macro'],abs_tol=1e-12)
    assert max(r['relative_nll'])==r['worst']
for key in ('macro','worst','micro'):
    best=min(rows,key=lambda r:r[key])
    print(key,best['quarters'],round(best[key],6))
