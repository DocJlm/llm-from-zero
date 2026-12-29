"""Verify the 1101 objectives, fixed training traces, and displayed results for all 16 batches."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='cc90aea149b00c99b139d0fb1abaf4915c3f18df'
BOOK='research/first-edition-review/part11-start-20261229'
LAB='reinforcement-experiments/labs/58-policy-gradient-tree/'
TESTS=['tests/'+name+'.test.mjs' for name in ('score-batch','course-directory','math-rendering','catalog-source-versions')]


def check(lab,site,z,files):
    record=json.loads(files[BOOK+'.json'])
    assert lab['evidence']==sha(files[BOOK+'.json']) and record['driver']==sha(files[BOOK+'.py'])
    assert record['released'] and record['batches']==lab['cases'] and len(record['listings'])==2
    assert record['listings'][0][-1].endswith('3/2') and record['listings'][1][-1].endswith('4/3')
    lesson=files[next(iter(lab['pages']))].decode()
    previous=lesson.split('### 一连四次都选 B')[0]
    assert lesson.count('### 一连四次都选 B')==1 and lesson.count('<ScoreBatch />')==1
    assert previous.count('展开解答')==0 and lesson.count('展开解答')==6
    evidence=record['lab']
    assert evidence['archive']==lab['archive']['sha256']
    assert evidence['members']=={s[len(LAB):]:sha(z.read(s)) for s in z.namelist() if s.startswith(LAB) and not s.endswith('/')}
    assert evidence['identicalExceptPython'] and len(evidence['generated'])==7
    report=json.loads(z.read(LAB+'outputs/cpu-formal-v1/report.json'))
    assert report['software']==evidence['originalSoftware']
    assert evidence['currentSoftware']==dict(report['software'],python='3.12.14')
    assert evidence['steps']==6 and evidence['replayed']==3
    assert evidence['verification']['checks']==30 and evidence['verification']['finite_difference_coordinates']==18
    for recipe,steps in report['variants'].items():
        assert [step['exact_return_after'] for step in steps]==evidence['returns'][recipe]
        assert abs(steps[0]['exact_return_before']-4/3)<1e-14
    assert len(site['states'])==68
    for w in (320,1280):
        for px in (17,22):
            expected=[[1101,'exercise',px==17]]
            for row,actions in zip(lab['cases'],product('AB',repeat=4),strict=True):
                n=actions.count('A')
                numerator=3**(4-n)
                grad=(n*2.25-(4-n)*0.25)/4
                p=1/(1+3*math.exp(-grad/10))
                assert ''.join(actions)==row['actions'] and abs(p-row['nextA'])<1e-15
                assert F(row['probability'])==F(numerator,256) and F(row['meanDirection'])==grad
                expected.append([1101,row['actions'],f'{numerator}/256',f'{grad:.3f}',f'{p*100:.2f}%','高' if n else '低'])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1101],TESTS,check)
