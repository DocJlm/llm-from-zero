"""Match 1107 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='b39c5293dad4338b79494f72afc913f0a5b55539'
STEM='research/first-edition-review/part11g-goals-20261229'
TESTS=["tests/verifier-slots.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/fraction-rewards.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('reinforcement-experiments/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part11-replay-61-63-20261229'
    assert lab['replay']==sha(files[proof+'.json'])
    roll=json.loads(files[proof+'.json'])
    assert roll['released'] and roll['driver']==sha(files[proof+'.py'])
    step=roll['runs']['63']
    assert step['verifiedArchived'] and step['verifiedNew'] and step['equalResults'] and step['refusedOverwrite']
    report=json.loads(z.read('reinforcement-experiments/labs/63-answer-verifiers/outputs/cpu-formal-v1/report.json'))
    assert lab['results']==step['results']==sha(json.dumps(report['results'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
    assert len(lab['listings'])==1 and lab['listings'][0]['output']==['501/50 1/50 1/50 correct']
    assert lab['statuses']=={c['id']:c['result']['status'] for c in report['results']['cases']}
    assert len(lab['statuses'])==36 and lab['extraCases']==14 and lab['missing']=='TypeError'
    assert lab['prm']==['729/1000','297/400']
    assert len(site['states'])==108 and len(lab['cases'])==12
    assert len(lab['fractions'])==8 and lab['fractions']==json.loads(files['docs/.vitepress/theme/data/fraction-rewards.json'])
    for w in [320,1280]:
        for px in [17,22]:
            expected=[[1107,'exercise',px==17]]
            for n,s,seen,won,lost,empty in lab['cases']:
                assert seen==n*6 and lost==n*(n-1)*(s-1) and won+lost==seen and empty==[12,4,0,0][n-1]
                expected.append([1107,'draw',n,s,seen,won,lost,empty])
            for mode in ['parts','lab']:
                def row(t):
                    return [t['first'],*t['parts'],t['sum']] if mode=='parts' else [t['field'],*t['lab']]
                x=row(lab['fractions'][0])
                for t in lab['fractions'][1:]:
                    y=row(t)
                    outcome='两份同分' if x[-1]==y[-1] else ('甲得分高' if x[-1]>y[-1] else '乙得分高')
                    expected.append([1107,mode,t['field'],outcome,x,y])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1107],TESTS,check)
