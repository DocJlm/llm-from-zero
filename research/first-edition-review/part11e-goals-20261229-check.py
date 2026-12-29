"""Match 1105 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='29c3746d9a597bdee03e5a6d170c791439de20eb'
STEM='research/first-edition-review/part11e-goals-20261229'
TESTS=["tests/ppo-checks.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('reinforcement-experiments/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part11-replay-61-63-20261229'
    assert lab['replay']==sha(files[proof+'.json'])
    roll=json.loads(files[proof+'.json'])
    assert roll['released'] and roll['driver']==sha(files[proof+'.py'])
    step=roll['runs']['61']
    assert step['verifiedArchived'] and step['verifiedNew'] and step['equalResults'] and step['refusedOverwrite']
    report=json.loads(z.read('reinforcement-experiments/labs/61-ppo-clipping/outputs/cpu-formal-v1/report.json'))
    assert lab['results']==step['results']==sha(json.dumps(report['results'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
    assert len(lab['listings'])==1 and lab['rates']==[4,2,6] and lab['unitRatio']==[.5,0.]
    assert lab['derivative']=='41/800' and abs(lab['loss']-2/15)<1e-14
    assert len(site['states'])==48 and len(lab['cases']['scalar'])==202
    for a,n,bound,value,left,right in lab['cases']['scalar']:
        assert value==min(a*n,bound) and bound==min(120,max(80,n))*a
        assert (left!=right)==((a,n) in [(2,120),(-2,80)])
    for w in [320,1280]:
        for px in [17,22]:
            expected=[[1105,'exercise',px==17],[1105,'sweep',2,101],[1105,'sweep',-2,101]]
            for r in lab['cases']['stops']:
                expected.append([1105,'stop',r['size'],r['target'],r['index'],r['updates'],f"{r['logged']+0.:.5f}",f"{r['final']:.5f}"])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1105],TESTS,check)
