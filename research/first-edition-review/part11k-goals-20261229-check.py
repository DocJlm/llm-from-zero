"""Match 1111 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='2de0c201dcb5205abc60b6f0f633dae56914f49a'
STEM='research/first-edition-review/part11k-goals-20261229'
TESTS=["tests/resident-kv.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/mermaid-fence.test.mjs","tests/batch-versions.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('reinforcement-experiments/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part11-replay-65-20261229'
    assert lab['replay']==sha(files[proof+'.json'])
    run=json.loads(files[proof+'.json'])
    assert run['driver']==sha(files[proof+'.py']) and run['released'] and run['sources']==lab['sources']
    assert run['archive']==lab['archive'] and run['counts']['main_execution']['rollout_responses']==192
    assert len(lab['listings'])==2 and lab['listings'][1]['output'][0]==lab['reversed'][0]
    assert lab['listings'][1]['output'][1]!=lab['reversed'][1] and lab['memory']['parameters']==31040
    assert len(lab['cases'])==9 and len(lab['scores'])==18 and len(site['states'])==112
    for w in [320,1280]:
        for px in [17,22]:
            expected=[[1111,'exercise',px==17]]
            for c,t,kv,total,left in lab['cases']:
                assert kv==2*24*c*t*4*128*2 and total==20*10**9+kv and left==24*2**30-total
                expected.append([1111,c,t,f'{total/2**30:.3f} GiB','已超出' if left<0 else '尚余'])
            for overlap,refresh,delay,total,gpu,gap,rows in lab['scores']:
                assert total==rows[-1][3] and gpu==total*(8 if overlap else 4) and gap==max(r[-1] for r in rows)
                expected.append([1111,'timing',overlap,refresh,delay,total,gpu,gap])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1111],TESTS,check)
