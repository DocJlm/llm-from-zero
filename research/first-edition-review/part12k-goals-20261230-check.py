"""Match 1211 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='cf912bb6536ec72ba765244b603efff78722087a'
STEM='research/first-edition-review/part12k-goals-20261230'
TESTS=["tests/shard-lifetime.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    base='research/first-edition-review/part12-parallel-replay-20261230'
    row=base+'-73.json'
    assert lab['replay']==sha(files[row]) and lab['bundle']==sha(files['research/first-edition-review/part12_parallel.py'])
    replay=json.loads(files[row])
    assert replay['lab']==73 and replay['released'] and replay['driver']==sha(files[base+'.py'])
    for field in ('archive','pin','bundle','sources'):assert lab[field]==replay[field]
    result=replay['result']
    report=json.loads(z.read('training-systems/labs/73-sharded-training-state/results/reference-v1/report.json'))
    key=lambda x:sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert replay['reference']==key(report)
    for field,digest in result.get('matched',{}).items():assert key(report[field])==digest
    assert result['checks']==8 and result['compared']==52 and len(lab['parsed'])==5
    assert report['checkpoint']['restored_alias_is']==[True,True]
    assert len(report['payload']['events'])==34
    assert len(site['links'])==2 and len(site['states'])==116
    for w in (320,1280):
        for size in (17,22):
            seen=set()
            for width,px,n,label,*data in site['states']:
                if (width,px)!=(w,size):continue
                assert n==1211
                if label=='exercise':
                    assert data==[px==17]
                    seen.add(label)
                elif label=='move':seen.add(tuple(data))
                else:
                    i,out=data
                    slots=lab['cases'][label][i]
                    assert out==[i+1,8*sum(slots),[f'{k} 槽 · {8*k} 字节' for k in slots],i==0,i==11]
                    assert out[1]==report['payload']['snapshots'][i]['bytes_per_rank'][int(label)]
                    seen.add((label,i))
            assert seen=={'exercise'}|{(r,i) for r in '01' for i in [*range(12),'11','12']}


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1211],TESTS,check)
