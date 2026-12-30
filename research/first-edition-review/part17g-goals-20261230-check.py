"""Match 1707 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='a4ef5a6cdfdcf46f3d1803485d85a1da38448652'
STEM='research/first-edition-review/part17g-goals-20261230'
TESTS=["tests/small-lm-project.test.mjs","tests/cpu-pair.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    assert [v['entries'] for v in z]==[239,41]
    for name,kind in [('small-model','single'),('pair-replay','pair')]:
        path='research/first-edition-review/part17-'+name+'-20261230'
        data=json.loads(files[path+'.json'])
        assert data['released'] and sha(files[path+'.json'])==lab[kind] and sha(files[path+'.py'])==data['driver']
        if kind=='single':
            assert sum(v['updates'] for v in data['runs'].values())==36
            assert data['runs']['continuous']['history']==data['runs']['resumed']['history']
            assert len(data['outputs'])==8 and not data['gpu']
        else:
            assert data['files_equal']==[True,False] and data['updates']==8 and data['targets']==512
            assert all(len(v['equal'])==9 and all(v['equal'].values()) for v in data['boundaries'])
    samples={(v['condition'],v['id']):v for v in lab['cases']['samples']}
    assert len(samples)==8 and all(v['utf8']['decode_error'] is not None for v in samples.values())
    expected=dict(exercise=1,command=2,materials=2,draws=8,sample=256)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1707
        counts[w,px,key]+=1
        if key=='sample':
            mode,name,step,selected=args
            assert samples[mode,name]['trace'][step-1]['sampled_id']==selected
        elif key=='draws':
            step,rank,which,draws=args
            saved,=[v for v in lab['scores']['records'] if v['step']==step]
            assert saved['samples'][rank][which]==draws
        elif key=='materials':assert (args[1],args[2])==dict(author=(30,False),public=(22000,True))[args[0]]
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==1076 and len(site['links'])==4


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1707],TESTS,check)
