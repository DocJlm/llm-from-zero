"""Match 1103 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='453d6ac170fbbcb32c2d8c847e16d3709ed3bf34'
STEM='research/first-edition-review/part11c-goals-20261229'
TESTS=["tests/gae-bias.test.mjs","tests/reverse-records.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('reinforcement-experiments/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert len(lab['sources'])==13 and len(lab['listings'])==2 and len(site['states'])==148
    saved=json.loads(z.read('reinforcement-experiments/labs/59-advantage-estimators/outputs/cpu-formal-v2/report.json'))
    assert sha(json.dumps(saved['results'],sort_keys=True).encode())==lab['resultsSHA']
    assert saved['verification']==lab['verification'] and lab['verification']['check_count']==44
    assert lab['episodesTested']==6 and lab['whereDtype']=='torch.float32'
    assert lab['cases']['episodes']==json.loads(files['docs/.vitepress/theme/data/episode-stop.json'])
    assert len(lab['cases']['episodes'])==len(lab['cases']['gaes'])==18
    assert lab['baseline']==dict(variances=['125/81','53/81','1/2','1145/81'],batch='5/18',other='5/9')
    assert lab['reverse'][0]==[[1.03,1.5],[3.622,5.1]]
    for width in (320,1280):
        for px in (17,22):
            expected=[[1103,'exercise',px==17]]
            for r in lab['cases']['gaes']:
                g,l=F(str(r['gamma'])),F(str(r['lam']))
                assert F(r['exactBias'])==F(2,9)*g*(1-l)*(r['ea']-r['eb'])
                assert abs(r['mean']-r['target']-r['bias'])<1e-12
                errors=['+'+str(x) if x>0 else str(x) for x in (r['ea'],r['eb'])]
                expected.append([1103,'grad',r['gamma'],r['lam'],r['critic'],*errors,
                                 *(f'{r[key]:.6f}' for key in ['target','mean','bias','variance'])])
            for r in lab['cases']['episodes']:
                a,b=r['collected'],r['replay']
                expected.append([1103,'stop',r['cap'],r['rule'],r['separate'],str(a['score'])+' 分',
                                 str(b['score'])+' 分',a['next_prompt'],b['next_prompt']])
            assert [r[2:] for r in site['states'] if r[:2]==[width,px]]==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1103],TESTS,check)
