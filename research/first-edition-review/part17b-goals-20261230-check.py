"""Match 1702 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='1e4ad5cdbb73a65e10fc12b83f3a797fb9e1120c'
STEM='research/first-edition-review/part17b-goals-20261230'
TESTS=["tests/research-evidence.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    assert len(z)==1 and z[0]['entries']==11 and lab['checks']==6
    assert lab['claims']==['C'+str(i) for i in range(1,8)]
    assert lab['scores']['rates']['method_over_baseline']=='431/325'
    page=files[next(iter(lab['pages']))].decode().replace('\r\n','\n')
    expected=dict(exercise=1,command=2,rates=2,formula=6)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1702
        counts[w,px,key]+=1
        if key=='rates':
            assert F(args[1])==dict(throughput=F(106,325),time=F(106,431))[args[0]]
        elif key=='formula':
            p,rel,truth,printed,diff=args
            assert F(truth)==dict(same=1,orthogonal=0,tilted=F(9,25))[rel]
            assert F(truth)-F(printed)==F(diff)==F(p-1,p)
        elif key=='command':
            i,cmd=args
            assert cmd in page and cmd.startswith(['Get-FileHash -LiteralPath','python -X utf8 labs/116-evidence-reading/'][i])
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==44 and len(site['links'])==2


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1702],TESTS,check)
