"""Match 1704 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='8b673d314bc2d12c2f19d9933817ef33f0c2c7f8'
STEM='research/first-edition-review/part17d-goals-20261230'
TESTS=["tests/controlled-comparisons.test.mjs","tests/missing-condition.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    assert [v['entries'] for v in z]==[10,7] and lab['checks']==8
    assert lab['completions']==1024 and lab['comparisons']==2048
    assert lab['scores']['11']['zero']==[28,10]
    assert lab['scores']['01']['limits']['question'][::8]==['3/4','-1/4']
    expected=dict(exercise=1,command=2,factor=4,rng=4,ballot=1024)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1704
        counts[w,px,key]+=1
        if key=='ballot':
            hide,code,x,y=args
            assert hide in ('00','01','10','11') and 0<=code<256
            assert x==code.bit_count() and y==x+(code>>4).bit_count()
        elif key=='rng':
            mode,n,ok=args
            assert ok==(mode=='separate' or n==2)
        elif key=='factor':
            mode,factor,a,i=args
            c=lab['cases'][mode]['contrasts']
            assert a==c[factor+'_balanced_average'] and i==c['interaction_difference_of_differences']
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==4140 and len(site['links'])==4


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1704],TESTS,check)
