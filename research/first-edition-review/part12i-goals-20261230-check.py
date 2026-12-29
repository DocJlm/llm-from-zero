"""Match 1209 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='7628b33cd297431e514a61a5447a345198ae1439'
STEM='research/first-edition-review/part12i-goals-20261230'
TESTS=["tests/ring-chunk.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    base='research/first-edition-review/part12-parallel-replay-20261230'
    row=base+'-71.json'
    assert lab['replay']==sha(files[row]) and lab['bundle']==sha(files['research/first-edition-review/part12_parallel.py'])
    replay=json.loads(files[row])
    assert replay['lab']==71 and replay['released'] and replay['driver']==sha(files[base+'.py'])
    for field in ('archive','pin','bundle','sources'):assert lab[field]==replay[field]
    result=replay['result']
    report=json.loads(z.read('training-systems/labs/71-distributed-collectives/results/reference-v1/report.json'))
    key=lambda x:sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert replay['reference']==key(report)
    for field,digest in result.get('matched',{}).items():assert key(report[field])==digest
    assert result['checks']==16 and result['counts']['real_collectives']==0
    assert len(report['messages'])==72 and sum(lab['outputs']['remote'].values())==61
    assert lab['outputs']['world']==[15,26,37,48]
    assert len(site['links'])==2 and len(site['states'])==100
    for w in (320,1280):
        for size in (17,22):
            seen=set()
            for width,px,n,label,*data in site['states']:
                if (width,px)!=(w,size):continue
                assert n==1209
                if label=='exercise':
                    assert data==[px==17]
                    seen.add(label)
                    continue
                c=int(label)
                t,out=data
                src,dst,sent,old,slots=lab['cases'][label][t]
                packet,=[m for m in report['messages'] if m['phase']=='ring' and m['chunk']==c and m['round']==t]
                assert [src,dst,sent]==[packet['src'],packet['dst'],packet['values'][0]]
                assert old==report['ring_snapshots'][t]['ranks'][dst][c]['value']
                assert out[0]==label and out[2]==f'rank {src} → rank {dst}'
                for i,row in enumerate(report['ring_snapshots'][t+1]['ranks']):
                    item=row[c]
                    value,people=slots[i]
                    assert item==dict(value=value,origins=[[j,c] for j in people])
                    assert out[-1][i]==['rank '+str(i),str(value),'来自 '+'、'.join(map(str,people)),i==dst]
                seen.add((c,t))
            assert seen=={'exercise'}|{(i,j) for i in range(4) for j in range(6)}


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1209],TESTS,check)
