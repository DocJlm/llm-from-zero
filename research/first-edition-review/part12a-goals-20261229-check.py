"""Match 1201 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='79727e941ff73d99855728f1b60bcdc1715a18fb'
STEM='research/first-edition-review/part12a-goals-20261229'
TESTS=["tests/update-moments.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part12-replay-66-20261229'
    r=json.loads(files[proof+'.json'])
    assert lab['replay']==sha(files[proof+'.json']) and r['driver']==sha(files[proof+'.py']) and r['released']
    assert r['sources']==lab['sources'] and r['archive']==lab['archive'] and r['checks']==39
    assert r['losses']==[1.9008813935712774,1.8572724442506896]
    obs=json.loads(z.read('training-systems/labs/66-training-execution/results/reference-v1/observed.json'))
    assert len(obs['module_events'])==46 and len(obs['saved_events'])==len(obs['unpack_events'])==126
    raw=files['docs/.vitepress/theme/data/lab66-moments.json']
    assert lab['table']==sha(raw) and lab['cases']==json.loads(raw) and len(lab['cases'])==11
    assert len(lab['listings'])==3 and len(lab['listings'][2]['output'])==34
    assert lab['exampleCalls']==dict(forward=2,backward=2,step=1,targets=16)
    assert len(site['states'])==48
    for w in (320,1280):
        for px in (17,22):
            expected=[[1201,'exercise',px==17]]
            for i,(case,snap) in enumerate(zip(lab['cases'],obs['phase_snapshots'],strict=True)):
                assert case['entries']==snap['optimizer_state_entries'] and case['phase']==snap['phase']
                assert case['gradient']==sum(t['category']=='gradients' for t in snap['known_owned_tensors'])
                loss='未持有' if i in (0,5,10) else ('1.900881（第 0 版）' if i<5 else '1.857272（第 1 版）')
                expected.append([1201,'moment',i,int(i>=3)+int(i>=8),case['gradient'],case['entries'],loss])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1201],TESTS,check)
