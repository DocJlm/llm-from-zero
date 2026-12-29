"""Match 1411 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part14_inline import sha,verify

REV='5477fc3a9e99e21d35bcb723d1e529406947d743'
STEM='research/first-edition-review/part14k-goals-20261230'
TESTS=["tests/probe-patch.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['torch'].startswith('2.8.0') and lab['restored']
    assert len(lab['gradient_trace'])==8 and lab['code']['output']==['a 1.354424 2 2','c 1.354424 2 0']
    weight=0
    for loss,gradient in lab['gradient_trace']:
        assert math.isclose(loss,math.log1p(math.exp(-weight))) and math.isclose(gradient,-1/(1+math.exp(weight)))
        weight-=.5*gradient
    assert math.isclose(lab['final_weight'],weight)
    assert len(site['states'])==120 and len(lab['cases'])==27
    assert sum(r['natural'] for r in lab['cases'].values())==4
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1411
        if k=='exercise':assert data==[px==17]
        elif k=='command':
            assert data[0]==0 and data[1] in files[next(iter(lab['pages']))].decode()
            assert sha((data[1]+'\n').encode())==lab['code']['sha256']
        elif k=='reset':assert data==['-3']
        else:
            a,b,c=map(int,k.split(','))
            d=2*a+b
            label='平局' if d==0 else 'A' if d>0 else 'B'
            natural=a==b and a*c!=0
            assert lab['cases'][k]==dict(score=d,change=d+3,recovery=str(F(d+3,6)),natural=natural,
                                        reference=a==b==c==1,leader=label)
            assert data==[[str(a),str(b),str(c),f'2 × ({a}) + ({b}) = {d}',str(d),label,
                f'+{d+3}' if d>-3 else '0',str(F(d+3,6)),'是' if natural else '否','是' if a==b==c==1 else '否']]
        seen.add((w,px,k))
    assert len(seen)==120


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1411],TESTS,check)
