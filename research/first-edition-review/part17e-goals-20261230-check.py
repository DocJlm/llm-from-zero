"""Match 1705 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='684cd083f098f8c6a98e9302d806896c2481c67a'
STEM='research/first-edition-review/part17e-goals-20261230'
TESTS=["tests/failure-evidence.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    assert len(lab['history'])==6 and lab['checks']==8 and [v['entries'] for v in z]==[11,9]
    verdicts={(alpha,name):(zero,equiv) for alpha,name,zero,equiv in lab['results']}
    assert len(verdicts)==33 and verdicts[.05,'inside']==(True,True) and verdicts[.05,'outside']==(True,False)
    examples={item['id']:len(item['evidence']) for item in lab['cases']['archive']['cases']}
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1705
        counts[w,px,key]+=1
        if key=='interval':
            alpha,name,digits,zero,equiv=args
            assert digits in (4,8) and verdicts[alpha,name]==(zero,equiv)
        elif key=='archive':
            assert args[1]==examples[args[0]]
        seen.add((w,px,key,json.dumps(args)))
    expected=dict(exercise=1,command=1,archive=3,interval=66)
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==284 and len(site['links'])==4


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1705],TESTS,check)
