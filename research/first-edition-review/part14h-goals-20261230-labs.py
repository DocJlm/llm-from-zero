from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/14-evaluation-reliability/calibrating-confidence.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

import csv,math
from io import StringIO
from part11_proof import listings
data=list(csv.DictReader(StringIO(page.split('\x60\x60\x60csv\n')[1].split('\x60\x60\x60')[0])))
assert [r['example_id'] for r in data]==[f'CAL{i:02}' for i in range(1,9)]
assert all(r['origin']=='authored_probability_example' for r in data)
pairs=[(F(r['p']),int(r['y'])) for r in data]
assert sum((p-y)**2 for p,y in pairs)/8==F(87,400)
def loss(p,y):
    prob=p if y else 1-p
    return -math.log(prob) if prob else math.inf
assert loss(1,1)==loss(0,0)==0 and loss(0,1)==loss(1,0)==math.inf
for q in (F(0),F(1,4),F(1,2),F(1)):
    for i in range(11):
        p=F(i,10)
        assert q*(1-p)**2+(1-q)*p**2==q*(1-q)+(p-q)**2
        if 0<p<1:
            expected=q*loss(p,1)+(1-q)*loss(p,0)
            minimum=sum(w*loss(q,y) for y,w in [(0,1-q),(1,q)] if w)
            assert expected>=minimum-1e-12
scores={}
for n in (1,2,4,5,10):
    rows=[]
    gap=F(0)
    for i in range(n):
        left,right=F(i,n),F(i+1,n)
        take=[(p,y) for p,y in pairs if left<=p<right or (p==1 and right==1)]
        m=len(take)
        label='['+str(float(left)).removesuffix('.0')+', '+str(float(right)).removesuffix('.0')+(']' if i==n-1 else ')')
        x,y=None,None
        if m:
            x=sum(p for p,_ in take)/m
            y=F(sum(v for _,v in take),m)
            gap+=m*abs(x-y)
        rows.append([label,m,float(x) if m else None,float(y) if m else None])
    assert sum(v[1] for v in rows)==8
    scores[str(n)]=dict(rows=rows,ece=float(gap/8))
assert [v['ece'] for v in scores.values()]==[.125,.125,.175,.2,.2]
cases={}
for strict in [0,1]:
    for t in range(11):
        kept=[i for i,(p,y) in enumerate(pairs,1) if (p>F(t,10) if strict else p>=F(t,10))]
        wrong=sum(1-pairs[i-1][1] for i in kept)
        cases[f'{strict}-{t}']=dict(ids=kept,errors=wrong,risk=str(F(wrong,len(kept))) if kept else None)
assert cases['0-4']['risk']=='1/3' and cases['1-4']['risk']=='1/4'
assert cases['0-10']['risk'] is None
(_,code),=listings(PAGE,1)
assert code['output']==['1 [0.499755859375, 0.5] 1','4 [0.5, 0.5] 0']
# Strictly decreasing example in beta. Test the general variance identity on a three-logit row.
zs=[-1.,.25,1.]
def nll(beta):
    return math.log(sum(math.exp(beta*z) for z in zs))-beta*zs[1]
for beta in (.1,.5,1.,2.,4.):
    weights=[math.exp(z*beta) for z in zs]
    mu=sum(w*z for w,z in zip(weights,zs))/sum(weights)
    curvature=sum(w*(z-mu)**2 for w,z in zip(weights,zs))/sum(weights)
    h=1e-3
    assert abs((nll(beta+h)-2*nll(beta)+nll(beta-h))/h**2-curvature)<2e-7
    assert math.log1p(math.exp(-2*beta))<math.log1p(math.exp(-beta))
extras=dict(brier='87/400',log_loss=sum(loss(p,y) for p,y in pairs)/8,scores=scores,listing=code)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
