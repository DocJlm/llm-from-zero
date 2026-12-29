"""Match 1110 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='075603d59d3763375cdb8173b4e540c8a0db11d0'
STEM='research/first-edition-review/part11j-goals-20261229'
TESTS=["tests/pilot-budget.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/mermaid-fence.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('reinforcement-experiments/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part11-replay-64-20261229'
    assert lab['replay']==sha(files[proof+'.json'])
    run=json.loads(files[proof+'.json'])
    assert run['driver']==sha(files[proof+'.py']) and run['released'] and run['sources']==lab['sources']
    assert run['archive']==lab['archive'] and len(run['identical'])==5
    assert run['archived']['python']=='3.12.10' and run['new']['python']=='3.12.14'
    for source in ('archived','new'):
        record=run[source]
        assert record['mechanism_groups']==23 and record['events']==111 and record['comparisons']==2780
        assert record['status']=='pass' and record['model_runs']==0
    assert lab['subsets']==99 and lab['selections']==396 and len(lab['listings'])==2
    assert lab['macro'][1]==[3,'23/30','9/20','37/60','19/30','3/5']
    assert [row[-1] for row in lab['cases']]==['3/4','2/3','7/12','5/6','5/6','7/12']
    assert len(site['states'])==28
    for w in [320,1280]:
        for px in [17,22]:
            expected=[[1110,'exercise',px==17],[1110,'diagram',0,6,True],[1110,'diagram',1,7,True]]
            for total,even,normal in [(6,'3/4','2/3'),(8,'5/6','5/6')]:
                expected.extend([[1110,total,'hint',even,normal],[1110,total,'swapped',even,'7/12']])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1110],TESTS,check)
