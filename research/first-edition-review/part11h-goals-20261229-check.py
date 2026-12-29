"""Match 1108 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='7ca0f31a5e4f94fd8c9028ce10ad84657a7bc893'
STEM='research/first-edition-review/part11h-goals-20261229'
TESTS=["tests/rollout-budget.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('reinforcement-experiments/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part11-replay-65-20261229'
    assert lab['replay']==sha(files[proof+'.json'])
    run=json.loads(files[proof+'.json'])
    assert run['driver']==sha(files[proof+'.py']) and run['released'] and run['sources']==lab['sources']
    assert run['archive']==lab['archive'] and run['before']==run['after'] and len(run['checks'])==12
    assert run['total']['backward_completed']==129 and run['total']['rollout_responses']==304
    assert run['testCorrect']==[6,0] and run['rank'][2]==0
    main=json.loads(z.read('reinforcement-experiments/labs/65-small-reward-training/results/reference-v1/main/report.json'))
    assert len(lab['listings'])==1 and len(lab['cases'])==25 and len(site['states'])==104
    for line in lab['listings'][0]['output']:
        key,value=line.split()
        assert abs(float(value)-main['history'][9][key])<1e-12
    assert lab['signals']['correct']==102 and lab['signals']['mixed']==29 and lab['signals']['nonzero']==116
    wrong=[[r['outer'],i+1] for r in main['rollouts'] for i,g in enumerate(r['grades']) if not g['format_valid']]
    assert len(wrong)==5 and wrong==[row[:2] for row in lab['signals']['invalid']]
    assert lab['cases'][9]==[9,4,5,20,15,112]
    assert all(v[1]==6 for v in lab['validation']) and len(lab['validation'])==4
    for w in [320,1280]:
        for px in [17,22]:
            expected=[[1108,'exercise',px==17]]
            for step,done,pending,cursor,left,fresh in lab['cases']:
                assert done*2+int(bool(pending))==step==24-left and cursor*4+fresh==192
                expected.append([1108,'position',step,step%2,done,cursor,left,fresh])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1108],TESTS,check)
