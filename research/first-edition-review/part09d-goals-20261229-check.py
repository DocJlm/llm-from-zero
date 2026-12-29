"""Check the Lab49 v1/v2 comparison, sequence labels and interactive states."""
import json
import math
from pathlib import Path
from part09_audit import sha,verify

REV='eefb2f4ea0ae25ad4ca29f0afd874aa8722c3be1'


def check(lab,site,z,files):
    labroot='architecture-experiments/labs/49-moe-mtp/'
    history='architecture-experiments/research/reading/moe-mtp-repair-before/labs/49-moe-mtp/'
    raws=[z.read(labroot+'runs/cpu-fixed-v'+n+'/report.json') for n in ['1','2']]
    assert list(map(sha,raws))==lab['versions'] and lab['inMemory']
    old,new=map(json.loads,raws)
    assert old!=new and dict(old,sources=new['sources'])==new
    for base,version in [(history,old),(labroot,new)]:
        for name,h in version['sources'].items():
            assert sha(z.read(base+name))==h
    assert lab['loads']['drops']==[240,240,240]
    assert [round(lab['loads']['losses'][k],6) for k in '012']==[2.419196,2.436191,2.436980]
    assert [r['alpha'] for r in lab['alpha']]==[0,.01,.03]
    for row in lab['alpha']:
        assert row['old']==old['moe']['auxiliary']['mean_of_two_group_losses']
        assert math.isclose(row['fixed'],row['old']*100*row['alpha'])
        assert math.isclose(row['whole'],new['moe']['auxiliary']['whole_group_loss']*100*row['alpha'])
    assert len(lab['listings'])==6
    cases=lab['cases']
    assert cases==json.loads(files['docs/.vitepress/theme/data/future-tokens.json'])
    for mode,r in lab['probe'].items():
        assert cases['labels']==new['mtp'][mode]['labels']
        assert r['loss']==new['mtp'][mode]['loss']
        assert abs(sum(v['contribution'] for v in r['rows'])-r['loss'])<1e-14
        for j,changes in r['perturb'].items():
            assert [x!=0 for x in changes]==[mode=='sequential' and int(j)<=h for h in range(3)]
    assert len(site['states'])==392
    for w in (320,1280):
        for px in (17,22):
            expected=[[k,'exercise',px==17] for k in (907,908)]
            for m in ('parallel','sequential'):
                for line in range(2):
                    for k in range(3):
                        for i in range(8):
                            label=cases['labels'][line][i][k]
                            active=cases['active'][m][k][line][i]
                            expected.append([908,m,line,k+1,i,label,active])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[907,908],["tests/future-tokens.test.mjs","tests/math-rendering.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs"],check)
