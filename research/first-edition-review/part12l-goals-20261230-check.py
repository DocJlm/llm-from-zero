"""Match 1212 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='af910ea9d280259d33f5dcc20a4601e9685ef763'
STEM='research/first-edition-review/part12l-goals-20261230'
TESTS=["tests/rank-groups.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    base='research/first-edition-review/part12-parallel-replay-20261230'
    row=base+'-74.json'
    assert lab['replay']==sha(files[row]) and lab['bundle']==sha(files['research/first-edition-review/part12_parallel.py'])
    replay=json.loads(files[row])
    assert replay['lab']==74 and replay['released'] and replay['driver']==sha(files[base+'.py'])
    for field in ('archive','pin','bundle','sources'):assert lab[field]==replay[field]
    result=replay['result']
    report=json.loads(z.read('training-systems/labs/74-tensor-context-parallel/results/reference-v1/report.json'))
    key=lambda x:sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert replay['reference']==key(report)
    for field,digest in result.get('matched',{}).items():assert key(report[field])==digest
    assert result['compared']==207 and result['checks']==7
    assert lab['pairs']==dict(mlp_tp=71,mlp_tp_sp=71,attention_cp=65)
    assert [round(x,6) for x in lab['remote']]==[.802224,.526078]
    assert len(site['links'])==2 and len(site['states'])==136
    for w in (320,1280):
        for size in (17,22):
            seen=set()
            for width,px,n,label,*data in site['states']:
                if (width,px)!=(w,size):continue
                assert n==1212
                if label in ('exercise','combined'):
                    assert data==[px==17]
                    seen.add(label)
                else:
                    i,out=data
                    coords,group,change=lab['cases'][label][i]
                    expected=sorted(i^delta for delta in {'TP':[0,1],'CP':[0,2],'DP':[0,4],'DP+CP':[0,2,4,6]}[label])
                    assert group==expected and i==sum(x*(2**k) for k,x in enumerate(coords))
                    assert out==[label,i,[r for r in group if r!=i],coords,
                                 ['可变' if j in change else '固定' for j in range(3)],label+' 组 · '+'、'.join(map(str,group))]
                    seen.add((label,i))
            assert seen=={'exercise','combined'}|{(r,i) for r in ('TP','CP','DP','DP+CP') for i in range(8)}


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1212],TESTS,check)
