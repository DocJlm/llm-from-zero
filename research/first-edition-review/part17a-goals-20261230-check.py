"""Match 1701 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='a9156ac5ae04738167d54d015247b273c139f8bf'
STEM='research/first-edition-review/part17a-goals-20261230'
TESTS=["tests/research-question.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    assert lab['tests']==8 and lab['model_runs']==0 and [v['entries'] for v in z]==[9,7]
    assert lab['scores']['states']['not_run']==[None,None,['3/8','1/2']]
    assert lab['scores']['states']['timeout']==['3/8','1/3',['3/8','3/8']]
    assert lab['cases']['input']['cases'][5]['B']==dict(state='timeout',success=None)
    c=lab['census']
    assert [c[k] for k in ('all_tables','opposite','one_tie','other')]==[65536,464,11162,53910]
    expected=dict(exercise=1,command=2,weights=2,states=4,toggle=1,pair=81,zero=1)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1701
        counts[w,px,key]+=1
        if key=='pair':
            u,v,x,y,n=args
            assert abs(u)<=4 and abs(v)<=4 and F(x)==F(u+v,8) and F(y)==F(2*u+v,12)
            assert n==math.comb(8,u+4)*math.comb(8,v+4)
        elif key=='states':
            assert args[1]==lab['scores']['states'][args[0]][0]
        elif key=='weights':
            assert args[1]=={'question':'3/8','parent':'1/3'}[args[0]]
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==368 and len(site['links'])==4


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1701],TESTS,check)
