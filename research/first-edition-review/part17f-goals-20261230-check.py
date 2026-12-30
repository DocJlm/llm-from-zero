"""Match 1706 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='c87ad3156d7cd476c9e8150729356bf41e4cf089'
STEM='research/first-edition-review/part17f-goals-20261230'
TESTS=["tests/research-records.test.mjs","tests/record-evidence.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    assert [v['entries'] for v in z]==[26,15] and lab['checks']==10
    assert lab['anchor']['external_anchor_supplied'] and lab['anchor']['files_checked']==8
    assert len(lab['attempts'])==4 and lab['states']==62 and lab['model_runs']==0
    expected=dict(exercise=1,command=4,resources=2,integrity=6,time=62,packet=5)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1706
        counts[w,px,key]+=1
        if key=='time':
            n,kind,known,union,complete=args
            assert 150<=n<=180 and known==420+2*(n-120) and union==240+max(n-160,0)
            assert complete==(kind=='release_confirmed')
        elif key=='packet':
            variant,*flags=args
            assert all(flags)==(variant=='unaltered')
        elif key=='integrity':
            case,mode,passed=args
            item,=[r for r in lab['cases']['integrity_cases'] if r['id']==case]
            assert passed==next(r['accepted'] for r in item['outcomes'] if r['mode']==mode)
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==320 and len(site['links'])==4


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1706],TESTS,check)
