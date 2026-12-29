"""Check Part X lessons 1006, 1007 against the reviewed version."""
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='88aaf30e3c8a912ee18e870cb34c7f1418460c94'


def check(lab,site,z,files):
    assert lab['inMemory']
    board=lab['cases']
    assert json.loads(files['docs/.vitepress/theme/data/preference-weights.json'])==board
    assert len(lab['listings'])==5 and len(site['states'])==72
    base='finetuning-experiments/labs/55-dpo/outputs/cpu-formal-identity-v2/'
    raw=z.read(base+'report.json')
    assert sha(raw)==board['report']
    assert lab['states']==[sha(z.read(base+f'step{i}.pt')) for i in (0,1)]
    ref=json.loads(raw)
    assert board['dpo']['pairs']==ref['before']['pair_losses']
    assert board['dpo']['initialMargins']==ref['before']['margins']
    flat,group=board['dpo']['results']
    assert flat['margins']==ref['after']['margins'] and flat['pairs']==ref['after']['pair_losses']
    assert flat['margins'][1]>0>group['margins'][1]
    assert group['pairs'][1]>board['dpo']['pairs'][1]
    assert len(lab['checks'])==len(lab['central'])==2
    for row,diffs in zip(lab['checks'],lab['central']):
        assert row['count']==192 and row['gradientError']<2e-14 and len(diffs)==13 and max(diffs)<2e-10
    def transition(a,b):
        return f'{a:.6f} → {b:.6f}'
    for width in [320,1280]:
        for size in [17,22]:
            expected=[]
            for k,key in [(1006,'rm'),(1007,'dpo')]:
                expected.append([k,'exercise',size==17])
                data=board[key]
                for mode,row in enumerate(data['results']):
                    weights=[1/6]*3+[.5] if mode else [.25]*4
                    assert weights==row['weights'] and row['loss']>row['after']
                    assert abs(math.fsum(a*b for a,b in zip(weights,data['pairs']))-row['loss'])<1e-14
                    for i,u in enumerate(data['pairs']):
                        focus=transition(.1,row['updated'][1]) if k==1006 else transition(data['initialMargins'][i],row['margins'][i])
                        expected.append([k,'comparison',mode,i,f'{u:.6f}',f'{u*weights[i]:.6f}',transition(row['loss'],row['after']),focus])
            assert [r[2:] for r in site['states'] if r[:2]==[width,size]]==expected


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1006,1007],["tests/preference-weights.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/math-rendering.test.mjs"],check)
