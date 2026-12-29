"""Match 1102 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='dfc0c88bd0ffefbf0936faffbdc8488e7c7dde60'
STEM='research/first-edition-review/part11b-goals-20261229'
TESTS=["tests/shared-logits.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('reinforcement-experiments/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    previous='research/first-edition-review/part11-start-20261229.json'
    assert lab['prior']==sha(files[previous]) and len(lab['sources'])==15
    assert len(lab['recomputed'])==6 and lab['maxTreeError']<2e-8 and lab['maxScoreError']<1e-9
    assert lab['examples']['variances']==['3/16','1/8'] and lab['examples']['resampled']==['AA','BA']
    assert lab['sampleAverage']==1.5 and lab['tokenMeanGradient']==[-.25,-.140625,-.1875]
    report=json.loads(z.read('reinforcement-experiments/labs/58-policy-gradient-tree/outputs/cpu-formal-v1/report.json'))
    for recipe,step,gradient,after in lab['recomputed']:
        item=report['variants'][recipe][step]
        assert item['ascent_direction']==gradient and item['exact_return_after']==after
    assert len(lab['cases'])==len({(r['start'],r['chosen'],r['reward']) for r in lab['cases']})==27
    assert len(site['states'])==112 and len(lab['listings'])==2
    direction=lambda n:'上升' if n>0 else '下降' if n<0 else '不变'
    for width in (320,1280):
        for px in (17,22):
            states=[[1102,'exercise',px==17]]
            for row in lab['cases']:
                k,a,r=[row[t] for t in ('start','chosen','reward')]
                i='ABC'.index(a)
                d=F(1)+F(2)**k+F(4)**k
                slope=[1,2,0][i]
                g=(slope-(F(2)**k+2*F(4)**k)/d)*r
                assert math.isclose(row['new'],k*math.log(2)+float(g)/10,abs_tol=1e-15)
                label=a+' 的原始分数'+direction(slope*g)+'，概率'+direction(r if g else 0)+'。'
                states.append([1102,k,a,r,f'{float(g):.4f}',label])
            assert [s[2:] for s in site['states'] if s[:2]==[width,px]]==states


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1102],TESTS,check)
