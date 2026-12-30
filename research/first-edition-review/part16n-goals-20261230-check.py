"""Match 1614 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='b2f068b254908afde6e6e47558f3b638ba4d4835'
STEM='research/first-edition-review/part16n-goals-20261230'
TESTS=["tests/dit-interactions.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    path='research/first-edition-review/part16-dit-replay-20261230'
    cpu=json.loads(files[path+'.json'])
    assert sha(files[path+'.json'])==lab['cpu'] and sha(files[path+'.py'])==cpu['driver']
    assert lab['answers']==9 and lab['answer_script']==sha(files['research/check-dit-answers-v1.py'])
    assert cpu['archives']==z and [v['entries'] for v in z]==[69,24,42,424]
    r=cpu['results']
    assert r['probe']['checkpoints_verified'] and r['probe']['saved']['gradient_tensors']==930
    assert [r['probe']['updates'],r['probe']['backwards']]==[24,36]
    assert all(v['correct']['outside']==0 and v['wrong']['outside']==4677 and abs(v['wrong']['norm_ratio']-17/24)<1e-6 for v in r['padding']['records'])
    assert r['restored']['diagnostic_only_updates']==52 and r['restored']['rejected']==7
    assert r['windows']['windows']==96 and r['windows']['measured_presentations']==115200
    s=lab['scores']
    expected=dict(exercise=1,command=1,copy=6,patch=84,attention=24,modulation=8,gradient=24,budget=14,guidance=84,probe=36,resume=52)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        counts[w,px,key]+=1
        assert k==1614
        if key=='patch':
            n,j,bad,ch,num=args
            assert 0<=j<16//n**2 and ch in (0,1) and num==(32-32//(n*n) if bad else 0)
        elif key=='guidance':
            entry,n,scale,active,last=args
            assert n in [3,4] and 0<=scale<=5 and (4*scale)%1==0
            assert active==(n if entry=='always-two' else None if scale<1 else 0 if scale==1 else 3)
            assert last==(None if active is None else -2+scale*6 if active==4 else 4)
        elif key=='probe':
            assert args in s['steps'] and args[-1]==r['probe']['saved']['patterns'][args[0]][args[2]-1]
        elif key=='resume':
            kind,i,values=args
            assert s['timeline'][kind][i-8]['diff']==values
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==1336 and len(site['links'])==10


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1614],TESTS,check)
