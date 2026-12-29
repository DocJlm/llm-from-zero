"""Match 1104 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='826ea7ec50f9f782827e5fd136931ec85171cc06'
STEM='research/first-edition-review/part11d-goals-20261229'
TESTS=["tests/kl-gradient.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('reinforcement-experiments/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert len(lab['sources'])==11 and len(lab['listings'])==1 and lab['onlyPythonVersionDiffers']
    assert lab['oldRejected'] and lab['foreignVerified'] and lab['refusedOverwrite'] and len(set(lab['rejected']))==8
    report=json.loads(z.read('reinforcement-experiments/labs/60-policy-divergence/outputs/cpu-formal-v1/report.json'))
    assert len(report['core_checks'])==lab['checks']['core_checks']==28
    assert lab['checks']['max_finite_difference_error']==max(x['absolute_error'] for x in report['finite_differences'])
    assert report['observations']['tree']['root_prefix_derivative']==lab['rootTerm']
    assert len(lab['cases'])==18 and lab['maxGradientError']<1e-9 and len(site['states'])==76
    for width in [320,1280]:
        for px in [17,22]:
            expected=[[1104,'exercise',px==17]]
            for r in lab['cases']:
                key,k,b=r['key'],r['k'],r['attached']
                same=key=='equal'
                assert r['sameValue']==(same or k!=2)
                assert r['sameGradient']==(same or b==(k!=2))
                assert abs(sum(r['gradient']))<1e-13
                assert all(math.isfinite(v) for v in r['target'])
                text='数值'+('一致' if r['sameValue'] else '不同')+'，梯度'+('一致' if r['sameGradient'] else '不同')+'。'
                expected.append([1104,key,k,b,f"{r['mean']:.6f}",f"{r['kl']:.6f}",text])
            assert [r[2:] for r in site['states'] if r[:2]==[width,px]]==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1104],TESTS,check)
