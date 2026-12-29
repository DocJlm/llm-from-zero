"""Match 1214 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='facd91907b0fcd1a379d158237415736eb2a8952'
STEM='research/first-edition-review/part12n-goals-20261230'
TESTS=["tests/expert-route.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    base='research/first-edition-review/part12-parallel-replay-20261230'
    row=base+'-76.json'
    assert lab['replay']==sha(files[row]) and lab['bundle']==sha(files['research/first-edition-review/part12_parallel.py'])
    replay=json.loads(files[row])
    assert replay['lab']==76 and replay['released'] and replay['driver']==sha(files[base+'.py'])
    for field in ('archive','pin','bundle','sources'):assert lab[field]==replay[field]
    result=replay['result']
    report=json.loads(z.read('training-systems/labs/76-expert-dispatch/results/reference-v1/report.json'))
    key=lambda x:sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert replay['reference']==key(report)
    for field,digest in result.get('matched',{}).items():assert key(report[field])==digest
    assert result['checks']==7 and result['compared']==33
    assert lab['groups'][2]==[[2,6],[2,3],[0,2,4,6]]
    assert report['logical_payload']['total_remote_send_bytes']==360
    assert len(site['links'])==2 and len(site['states'])==36
    assert [a.index(2) for a in lab['cases']['2']['journey']]==[1,1,3,1,1]
    def pair(a):return '['+', '.join(f'{x:g}' for x in a)+']'
    seen=set()
    for w,px,n,label,data in site['states']:
        assert n==1214
        seen.add((w,px,label))
        if label=='exercise':
            assert data==(px==17)
            continue
        i=int(label)
        c=lab['cases'][label]
        assert c['Y']==report['candidate']['forward']['Y'][i//2]
        assert c['dX']==report['candidate']['backward']['dX'][i//2]
        assert data==[label,[f"token {i//2} → expert {c['expert']}",f"门权 {c['weight']:g}"],
                      [[c['src'] if j in (0,4) else c['dst'],row,i] for j,row in enumerate(c['journey'])],
                      [pair(c[k]) for k in ('z','weighted','dx','Y','dX')],f'与路径 {i^1} 合并']
    assert seen=={(w,p,l) for w in (320,1280) for p in (17,22) for l in ['exercise',*map(str,range(8))]}


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1214],TESTS,check)
