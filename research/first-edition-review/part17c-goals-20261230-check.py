"""Match 1703 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='087128bb7f9fa21bae9c7590d691bc036c25ba1f'
STEM='research/first-edition-review/part17c-goals-20261230'
TESTS=["tests/replication-target.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    assert [v['entries'] for v in z]==[12,10] and lab['tests']==6
    assert len(lab['replays'])==2 and all(v['states']==45 and v['cases']==9 and v['exact'] and not v['training'] for v in lab['replays'])
    assert len(lab['scores']['challenge']['cases'])==2
    expected=dict(exercise=1,command=2,probe=12,trace=40)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1703
        counts[w,px,key]+=1
        if key=='probe':
            fixture,adapter,ref,n=args
            assert n==(6 if ref=='declared' or adapter=='zero' else 4 if fixture=='challenge' else 2)
        elif key=='trace':
            dtype,m,fan,i,merged,training=args
            assert merged==(m and i in (1,2)) and training==(i in (0,3,4))
            case,=[c for c in lab['cases']['cases'] if (c['dtype'],c['merge_weights'],c['fan_in_fan_out'],c['zero_b_control'])==(dtype,m,fan,False)]
            assert case['states'][i]['passed']
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==220 and len(site['links'])==4


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1703],TESTS,check)
