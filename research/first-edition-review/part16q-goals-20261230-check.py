"""Match 1617 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='611244f408526931c4341efc513a9a468b383605'
STEM='research/first-edition-review/part16q-goals-20261230'
TESTS=["tests/unified-multimodal.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    for name,key in [('selection','selection'),('replay','cpu')]:
        path=f'research/first-edition-review/part16-unified-{name}-20261230'
        v=json.loads(files[path+'.json'])
        assert sha(files[path+'.json'])==lab[key] and sha(files[path+'.py'])==v['driver']
        assert v['training_updates']==0 and v['released']
        if key=='selection':
            assert v['selection']==1800 and v['validation_records']==6720
            assert v['archives']==z[1:] and v['curve']['validation_rows'][0]['successes']['Q']==86
        else:
            assert v['archive']==z[0] and v['tasks']==4032 and v['image_arrays']==1728
            assert all(item['verified']==dict(Q=384,G=96,R=96,E=96) for item in v['replay'])
    assert [v['entries'] for v in z]==[176,37,2950]
    assert lab['blind_pairs']==1152 and lab['commands']==5 and lab['images']==108
    runs=json.loads(files['docs/public/labs/unified-results/index.json'])['runs']
    expected=dict(exercise=1,command=5,copy=6,representation=20,vocab=18,attention=39,sampling=24,reduction=12,evaluation=4,pair=36)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1617
        counts[w,px,key]+=1
        if key=='pair':
            ident,success,areas=args
            row=runs[ident]
            assert success==[row['scores'][v] for v in ('color','brightness','position','pattern')]
            assert areas==[o['area'] for o in row['outputs']]
        elif key=='attention':
            assert args[2]==dict(block=93,causal=91,merged=97)[args[0]]
        elif key=='vocab':
            assert [3,4,2][args[0]]==args[3]
        elif key=='representation':
            policy,label,p,risk=args
            assert risk==dict(mean=4*p*(1-p),map=4*min(p,1-p),distribution=8*p*(1-p))[policy]
        elif key=='reduction':
            how,n,g=args
            assert abs(g-(3-3/n if how=='naive' else 1.5))<1e-10
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==660 and len(site['links'])==6


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1617],TESTS,check)
