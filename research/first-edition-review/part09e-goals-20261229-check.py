"""Join nine through eleven to the original report identities and replayed board."""
from fractions import Fraction
from pathlib import Path
import json
from part09_audit import sha,verify

REV='0c958f7f4f3797e9e7c539743f45809404999f09'


def check(lab,site,z,files):
    assert len(lab['listings'])==11 and lab['inMemory']
    summaries=lab['packages']
    assert set(summaries)=={'50','51','52'}
    for group in summaries.values():
        assert sha(z.read(group['path']))==group['sha256']
        for name,digest in group['files'].items():
            assert sha(z.read('architecture-experiments/'+name))==digest
    plans=lab['linear']['plans']
    assert len(plans)==7 and all(row['count']==32 and max(row['errors'])<2e-16 for row in plans)
    assert lab['linear']['restored']==[[k,n] for k in ['linear','kda'] for n in range(1,6)]
    assert lab['linear']['normal'][0]==[10/12,19/12,16/12]
    assert lab['linear']['reset'][0]==[1,1,2] and lab['linear']['normal'][1:]==lab['linear']['reset'][1:]
    ssd=lab['ssd']
    assert ssd['count']==64 and max(ssd['worst'])<1e-14
    assert [r['cut'] for r in ssd['restored']]==list(range(1,7))
    assert ssd['restored'][1]['cleared']==[0,0] and ssd['restored'][2]['cleared']==[0,.39375]
    assert lab['diffusion']['tv']=={str(k):str(Fraction(1,2*k)) for k in range(1,17)}
    ref=json.loads(z.read(summaries['52']['path']))
    assert lab['diffusion']['trajectories']==len(ref['trajectories'])==11
    assert lab['diffusion']['losses']==[s['values']['loss'] for s in ref['training']]
    board=json.loads(files['docs/.vitepress/theme/data/denoising-steps.json'])
    assert lab['cases']==board and [v['index'] for v in board['variants']]==[0,1,2,5]
    assert len(site['states'])==140
    for w in (320,1280):
        for px in (17,22):
            expected=[[k,'exercise',px==17] for k in [909,910,911]]
            for run in board['variants']:
                idx=run['index']
                saved=ref['trajectories'][idx]
                assert run['candidates']==saved['candidate_positions'] and run['display']==saved['display_ids']
                assert run['steps']==[{k:v for k,v in s.items() if k not in ('probabilities','confidence','after')}
                                     for s in saved['steps']]
                for row in (0,1):
                    for n,step in enumerate(saved['steps'],1):
                        output=''
                        if n==4:
                            text=' '.join(board['tokens'][i] for i in run['display'][row])
                            output='最终展示 · '+(text or '空串')
                        expected.append([911,idx,row,n,sorted(step['selected'][row]),output])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[909,910,911],["tests/denoising-steps.test.mjs","tests/math-rendering.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs"],check)
