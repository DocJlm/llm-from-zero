"""Match 1106 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='1ee9210c1a93272be20cd4566ee370e25fadd6df'
STEM='research/first-edition-review/part11f-goals-20261229'
TESTS=["tests/group-weights.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('reinforcement-experiments/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part11-replay-61-63-20261229'
    assert lab['replay']==sha(files[proof+'.json'])
    roll=json.loads(files[proof+'.json'])
    assert roll['released'] and roll['driver']==sha(files[proof+'.py'])
    step=roll['runs']['62']
    assert step['verifiedArchived'] and step['verifiedNew'] and step['equalResults'] and step['refusedOverwrite']
    report=json.loads(z.read('reinforcement-experiments/labs/62-group-relative-objectives/outputs/cpu-formal-v1/report.json'))
    assert lab['results']==step['results']==sha(json.dumps(report['results'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
    assert len(lab['listings'])==1 and lab['evaluations']==1053 and len(lab['cases'])==81
    assert report['results']['exact_means']==lab['exact'] and report['results']['metadata']['flow']['budget']==lab['budget']
    assert lab['cases']['ABBC'][:4]==[13,0,161/1920,-59/960]
    assert lab['cases']['ABCC'][0]==15 and lab['cases']['ABCC'][8]==lab['cases']['ABBC'][8]
    assert len(site['states'])==328
    for w in [320,1280]:
        for px in [17,22]:
            rows=[s[2:] for s in site['states'] if s[:2]==[w,px]]
            assert rows[0]==[1106,'exercise',px==17] and len(rows)==82
            for (n,k,t,v),(key,values) in zip(rows[1:],lab['cases'].items(),strict=True):
                assert n==1106 and key==k and t==values[0] and abs(float(v)-values[2])<5.00001e-7


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1106],TESTS,check)
