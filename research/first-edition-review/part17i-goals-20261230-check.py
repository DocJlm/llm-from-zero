"""Match 1709 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='7ac15d37f6649184ea6ec03754403ded2dd0ac7f'
STEM='research/first-edition-review/part17i-goals-20261230'
TESTS=["tests/assistant-research.test.mjs","tests/paragraph-coverage.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    assert [v['entries'] for v in z]==[2091,6]
    assert lab['processes']==5 and lab['model_calls']==0
    assert len(lab['controls'])==2 and all(v['saved_review_state']=='unreviewed' for v in lab['controls'])
    cases={(q,p):rows for q,p,rows in lab['cases']}
    assert len(cases)==48 and cases['P01-comparison','adjacent'][3]==[6,949,1]
    data=lab['scores']
    a,b=[data['tables']['all'][k] for k in ('atomic','adjacent')]
    assert a['complete']==[14,18] and b['complete']==[16,18]
    assert a['hits']==b['hits']==[32,36] and a['mean_coverage']==b['mean_coverage']=='25/27'
    expected=dict(exercise=1,command=2,pack=336,use=4,rate=12,filter=30)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1709
        counts[w,px,key]+=1
        if key=='pack':
            q,p,i,*row=args
            assert cases[q,p][i]==row
        elif key=='filter':assert args in data['filters']
        elif key=='use':
            policy,name,found=args
            assert dict(question=name,present=found) in data['uses'][policy]
        elif key=='rate':
            split,metric=args
            assert metric in data['tables'][split]['atomic']
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==1540 and len(site['links'])==4


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1709],TESTS,check)
