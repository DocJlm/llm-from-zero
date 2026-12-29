"""Match 1206 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='ff56498ffcab6cc116b5489f17cc0119278f1fe0'
STEM='research/first-edition-review/part12f-goals-20261229'
TESTS=["tests/recompute-closure.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part12-replay-67-70-20261229'
    assert lab['replay']==sha(files[proof+'.json']) and lab['bundle']==sha(files['research/first-edition-review/part12_bundle.py'])
    replay=json.loads(files[proof+'.json'])
    assert replay['driver']==sha(files[proof+'.py']) and replay['bundle']==lab['bundle'] and replay['released']
    assert lab['archive']==replay['archive'] and lab['pin']==replay['pin']
    assert all(replay['sources'][k]==v for k,v in lab['sources'].items())
    run=replay['runs']['68']
    report=json.loads(z.read('training-systems/labs/68-activation-recompute/results/reference-v1/report.json'))
    assert run['reference']==sha(json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert run['checks']==8 and run['sameNumericalEvidence']
    assert run['counts']['optimizer']['completed']==2
    assert run['counts']['original_forward_completed_targets']==16
    assert lab['forward']==dict(shape=[2,4,7],dtype='torch.float64',forwards=1,optimizerSteps=0)
    assert lab['figure']==sha(files['docs/public/images/training-systems/recompute-segments.svg']) and len(lab['code'])==4
    assert lab['groups']['ordinary']==[17224,33096,12800,1728,18568,2696,35792]
    assert lab['groups']['checkpoint']==[17224,2856,0,1728,1128,15496,18352]
    for name,row in lab['groups'].items():
        a,b,c,d,e,f,g=row
        assert g==a+e==b+f==a+b-c-d
        assert b==report['arms'][name]['observation']['at_F']['reachable_storage_bytes']
    expected=[]
    for width in (320,1280):
        for px in (17,22):
            base=[width,px,1206]
            expected.extend([base+[kind,px==17] for kind in ('exercise','code')])
            for early in (0,1):
                for c in (2,3,-2):
                    key=f'{c}/{early}'
                    row=lab['cases'][key]
                    y=1.5*c
                    trace=[3,9,y]+([] if early else [y*y])
                    assert [x[1] for x in row['events']]==trace
                    assert row['gradient']==4*y and row['output']==9 and row['independent']==2*y*c
                    labels=['−2' if c==-2 else str(c),'开' if early else '关']
                    formula=[f'2 × ({y:g}) = {2*y:g}',f'{2*y:g} × 2 = {4*y:g}']
                    expected.append(base+[key,[labels,trace,formula,[4*y,12,2*y*c],bool(early)]])
            expected.append(base+['overlap',px==17])
    assert len(site['links'])==2 and site['states']==expected and len(expected)==36


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1206],TESTS,check)
