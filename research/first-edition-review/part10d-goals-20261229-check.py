"""Check Part X lessons 1008 against the reviewed version."""
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='2b771d2895909a69759331268674f245b0f834af'


def check(lab,site,z,files):
    assert lab['inMemory']
    board=lab['cases']
    assert json.loads(files['docs/.vitepress/theme/data/prefix-gradient.json'])==board
    assert len(lab['listings'])==3 and len(site['states'])==76
    raw=z.read('finetuning-experiments/labs/56-distillation/outputs/cpu-formal-v1/report.json')
    assert sha(raw)==board['report']
    r=json.loads(raw)
    assert lab['points']==198 and lab['maxError']<5e-10
    exact=lab['exact']
    assert exact['futureError']<1e-14 and exact['entropyError']<1e-14 and min(exact['futureTerm'],exact['entropyTerm'])>1e-5
    assert [s[0] for s in exact['branches']]==list(r['branches'])
    for key,before,after in exact['branches']:
        branch=r['branches'][key]
        assert before==branch['before']['loss']
        assert abs(after-branch['after_loss_same_declared_formula_and_base_measure'])<1e-13
    for width in [320,1280]:
        for px in [17,22]:
            expected=[[1008,'exercise',px==17]]
            for kind in ['KL','CE']:
                def cost(t,v):
                    ce=-(t*math.log(v)+(1-t)*math.log(1-v))
                    return ce if kind=='CE' else ce+t*math.log(t)+(1-t)*math.log(1-t)
                a,b=cost(.55,.8),cost(.05,.1)
                for percent in [1,20,40,50,55,58,60,80,99]:
                    q=percent/100
                    left=(q-.6)/2
                    right=q*(1-q)*(a-b)/2
                    nums=[a,b,(cost(.6,q)+q*a+(1-q)*b)/2,left,right,left+right]
                    labels=['不变' if abs(k)<1e-12 else '调低' if k>0 else '调高' for k in [left,left+right]]
                    expected.append([1008,'root',kind,percent,[f'{v:.6f}' for v in nums],labels])
            assert [s[2:] for s in site['states'] if s[:2]==[width,px]]==expected


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1008],["tests/prefix-gradient.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/math-rendering.test.mjs"],check)
