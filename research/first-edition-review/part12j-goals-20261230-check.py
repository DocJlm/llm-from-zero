"""Match 1210 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='f926d932bbe55e788149b5becd74ca26403d4c99'
STEM='research/first-edition-review/part12j-goals-20261230'
TESTS=["tests/ddp-coordinate.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    base='research/first-edition-review/part12-parallel-replay-20261230'
    row=base+'-72.json'
    assert lab['replay']==sha(files[row]) and lab['bundle']==sha(files['research/first-edition-review/part12_parallel.py'])
    replay=json.loads(files[row])
    assert replay['lab']==72 and replay['released'] and replay['driver']==sha(files[base+'.py'])
    for field in ('archive','pin','bundle','sources'):assert lab[field]==replay[field]
    result=replay['result']
    report=json.loads(z.read('training-systems/labs/72-data-parallel-training/results/reference-linux-v1/run.json'))
    key=lambda x:sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert replay['reference']==key(report)
    for field,digest in result.get('matched',{}).items():assert key(report[field])==digest
    assert result['checks']==8 and result['compared']==432 and replay['platform']=='linux'
    assert result['counts']==report['validation']['actual_completed']
    assert lab['table']==sha(files['docs/.vitepress/theme/data/ddp-coordinate.json'])
    assert lab['shares']==sha(files['docs/.vitepress/theme/data/rank-shares.json'])
    assert lab['cases']==json.loads(files['docs/.vitepress/theme/data/ddp-coordinate.json'])
    assert lab['scores']==json.loads(files['docs/.vitepress/theme/data/rank-shares.json'])
    assert lab['verification']['gradients']==9180 and lab['verification']['picotron_rows']==60
    assert lab['sampler']['False']==[[[0,2,4],[1,3,0]],[[0,2],[1,3]]]
    assert len(site['links'])==4 and len(site['states'])==520
    prefix='training-systems/labs/72-data-parallel-training/results/reference-linux-v1/'
    for name in result['arrays']:
        role,case=name.split('/')
        src=json.loads(z.read(prefix+role+'-'+case+'.json'))
        assert result['arrays'][name]=={k:key(src[k]) for k in ('gradients','updated_parameters')}
    for w in (320,1280):
        for size in (17,22):
            seen=set()
            for width,px,n,label,*data in site['states']:
                if (w,size)!=(width,px):continue
                assert n==1210
                if label=='exercise':
                    assert data==[px==17]
                    seen.add(label)
                elif label=='shares':
                    i,t,out=data
                    r=lab['scores'][i]['rows']
                    if r:
                        item=r[t]
                        assert out[:8]==[f'1/{d}' if d else '—' for d in item['divisors']]
                        assert out[8:10]==item['shares']
                        assert abs(float(out[-2].replace('−','-'))-item['first'])<=5.0001e-9
                    else:assert out==['—']*8+[True]
                    seen.add((label,i,t))
                else:
                    i,out=data
                    entry=lab['cases'][label][i]
                    numbers=[x for field in ('before','initial','first','sync','updated') for x in entry[field]]
                    numbers.extend([entry['reference'],entry['expected']])
                    assert len(out)==14
                    for value,stored in zip(out[1:13],numbers,strict=True):
                        assert abs(float(value)-stored)<=5.0001e-9
                    assert math.isclose(float(out[-1]),abs(entry['sync'][1]-entry['reference']),rel_tol=.00051)
                    seen.add((label,i))
            assert seen=={'exercise'}|{(c,i) for c in ('A','B') for i in range(54)}|{('shares',j,t) for j in range(7) for t in range(3)}


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1210],TESTS,check)
