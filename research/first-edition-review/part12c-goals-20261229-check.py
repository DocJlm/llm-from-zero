"""Match 1203 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='22bbe05cf5de251b4c434b1502ad32f1329e6a72'
STEM='research/first-edition-review/part12c-goals-20261229'
TESTS=["tests/serial-roofline.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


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
    run=replay['runs']['69']
    report=json.loads(z.read('training-systems/labs/69-kernel-tiles/results/reference-v1/report.json'))
    assert run['reference']==sha(json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert run['checks']==27 and run['summary']['M']==[11,108,36,35]
    assert lab['addresses']==dict(calls=[36,72],first=[0,2,4,5],writes=35,readOnce=284,allReads=572)
    assert lab['figure']==sha(files['docs/public/images/training-systems/roofline-hypothetical.svg'])
    assert len(lab['cases'])==25 and len(site['states'])==108
    assert lab['listings'][0]['output']==['强度：2.0 FLOP/byte','时间下界：1.000 ms','速率屋顶：0.200 TFLOP/s']
    for w in (320,1280):
        for px in (17,22):
            expected=[[1203,'exercise',px==17],[1203,'figure',True]]
            for p,b,a,x,c,y,serial,pooled,gap in lab['cases']:
                assert serial==max(a,x)+max(c,y) and pooled==max(a+c,x+y)
                assert gap==serial-pooled and gap>=0
                expected.append([1203,p,b,serial,pooled,gap])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1203],TESTS,check)
