"""Match 1112 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='af735aaa94ee5ea4c8db02075e2cad065abdcc07'
STEM='research/first-edition-review/part11l-goals-20261229'
TESTS=["tests/equation-pairs.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('reinforcement-experiments/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part11-replay-65-20261229'
    assert lab['replay']==sha(files[proof+'.json'])
    run=json.loads(files[proof+'.json'])
    assert run['driver']==sha(files[proof+'.py']) and run['released'] and run['sources']==lab['sources']
    assert run['archive']==lab['archive'] and run['total']['rollout_responses']==304
    from part11_proof import git
    episode=lab['episodes']
    assert episode['pin']==run['pin']
    assert episode['source']==sha(git(run['pin'],'research/manifests/leedl-hw12-20261213-replay.json'))
    assert episode['driver']==sha(git(run['pin'],'research/reading/leedl-hw12-20261213-replay.py'))
    assert episode['records'][:2]==[['fixed',False,1,10089.90,-177.52],['limit',False,5,262.36,262.36]]
    table=files['docs/.vitepress/theme/data/lab65-equations.json']
    assert sha(table)==lab['table']
    rows=json.loads(table)
    assert len(rows)==len(lab['cases'])==16 and len(site['states'])==68
    assert sum(r['chosen']==r['gold'] for r in rows)==6
    assert sum(r['values'][-1]<r['values'][0] for r in rows)==8
    for row,expected in zip(rows,lab['cases'],strict=True):
        assert [row['prompt'],row['gold'],row['chosen'],*[f'{math.exp(-v)*100:.2f}%' for v in row['values']]]==expected
    for w in [320,1280]:
        for px in [17,22]:
            expected=[[1112,'exercise',px==17]]+[[1112,i,*r] for i,r in enumerate(lab['cases'])]
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1112],TESTS,check)
