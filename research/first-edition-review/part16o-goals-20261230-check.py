"""Match 1615 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='0c8a6ae7917a38ef2d66d7435b326e1a14d31235'
STEM='research/first-edition-review/part16o-goals-20261230'
TESTS=["tests/flow-interactions.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/flow-points.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    path='research/first-edition-review/part16-flow-replay-20261230'
    cpu=json.loads(files[path+'.json'])
    assert sha(files[path+'.json'])==lab['cpu'] and sha(files[path+'.py'])==cpu['driver']
    assert [v['entries'] for v in z]==[6,454] and cpu['packages']==z
    assert cpu['analytic_point_evaluations']==39229440 and cpu['network_calls']==cpu['updates']==0
    assert all(v['identical'] for v in cpu['observed']+cpu['reference'])
    assert len(cpu['reference'])==len(lab['assets'])==12 and len(cpu['observed'])==120
    assert (lab['blocks'],lab['commands'],lab['history'])==(9,14,[12,110,11]) and lab['refused_overwrite']
    assert lab['pairs']==30720 and max(lab['swap'][0])<min(lab['swap'][1])
    data={}
    for name in lab['assets']:
        v=json.loads(files[name])
        for row in v['rows']:
            data[v['route'],v['split'],row['nfe'],row['method']]=v,row
    assert len(data)==120
    expected=dict(exercise=1,command=9,copy=6,path=24,average=21,convert=30,coupling=3,solver=18,denominator=36,cancel=45,points=240)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        counts[w,px,key]+=1
        assert k==1615
        if key=='points':
            route,part,n,m,selected,slot,dist=args
            v,r=data[route,part,n,m]
            assert slot==(63 if selected else r['worst'])
            value=math.dist(v['baseline'][slot],r['dots'][slot]) if selected else r['maximum']
            assert math.isclose(dist,value,abs_tol=1e-14)
        elif key=='cancel':
            start,steps,total=args
            item,=[v for v in lab['scores']['cancel'] if v['start']==start and v['steps']==steps]
            assert abs(item['field']+item['solver']-total)<1e-13
        elif key=='path':
            path,clock,s,rate=args
            assert rate==dict(square=2*s,reverse=-1,forward=1)[clock]
        elif key=='denominator':
            world,micro,valid,masked=args
            assert masked==(-valid)%(world*micro)
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==1732 and len(site['links'])==4


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1615],TESTS,check)
