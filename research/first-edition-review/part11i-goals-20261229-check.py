"""Match 1109 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='97368a541d71ead5d807e4e3322d197534c9ca23'
STEM='research/first-edition-review/part11i-goals-20261229'
TESTS=["tests/reasoning-stages.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/mermaid-fence.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('reinforcement-experiments/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part11-replay-65-20261229'
    assert lab['replay']==sha(files[proof+'.json'])
    run=json.loads(files[proof+'.json'])
    assert run['driver']==sha(files[proof+'.py']) and run['released'] and run['sources']==lab['sources']
    assert run['archive']==lab['archive']
    assert lab['examples']==dict(keep=['BCD','BC','B'],hits=[1,2,0],votes=[24,9,5],average='1/4',coverage='2/3',selected=0)
    assert lab['diagrams']['weights']==[['B','Z'],['B','D1'],['D1','D2'],['B','D3'],['D3','R']]
    assert len(lab['diagrams']['materials'])==len(lab['diagrams']['olmo'])==7
    assert len(lab['cases'])==25 and len(site['states'])==112
    for w in [320,1280]:
        for px in [17,22]:
            expected=[[1109,'exercise',px==17],[1109,'diagram',0,11,True,True],[1109,'diagram',1,8,True,True]]
            for a,b,x,y,*diff in lab['cases']:
                if a=='Dev2' and b=='Dev3':assert [x,y,*diff]==['Dev1','V3-Base',41,5,61,63]
                if a==b:assert diff==[0]*4
                expected.append([1109,a,b,*diff])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1109],TESTS,check)
