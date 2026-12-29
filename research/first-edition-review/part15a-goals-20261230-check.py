"""Match 1501 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='16d47dce4029b76841d1f5648d92e63158011f5c'
STEM='research/first-edition-review/part15a-goals-20261230'
TESTS=["tests/delivery-clock.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['packets']==5 and len(lab['tests'])==19
    assert lab['errors']==[['client_error',None,'ConnectionError',0],['client_error',200,'JSONDecodeError',1]]
    assert len(lab['sources'])==6 and all(sha(z.read('inference-experiments/'+k))==v for k,v in lab['sources'].items())
    from zipfile import ZipFile
    from io import BytesIO
    assert len(lab['observed'])==3 and len(site['links'])==4
    with ZipFile(BytesIO(files[lab['extra']['path']])) as old:
        for name,item in lab['observed'].items():
            root='inference-cpu-record/'+name+'/'
            assert sha(old.read(root+'response.body'))==item['body_sha256']
            assert item['header_id'] is None and not any(k.lower()=='x-request-id' for k,v in json.loads(old.read(root+'response-headers.json')))
            assert item['status']==('client_stopped' if name=='cancel' else 'completed_length')
    assert len(lab['cases'])==12 and sum(map(len,lab['cases'].values()))==66
    assert [lab['cases']['0/'+str(i)][-1][-1] for i in range(8)]==[9.5,9.5,9.5,8,9.5,9.5,12,13]
    seen=set()
    for w,px,n,key,*data in site['states']:
        assert n==1501 and all(d==0 for *_,d in site['visits'])
        if key=='exercise':assert data==[px==17]
        elif key=='diagram':assert data==[False]
        else:
            j,display=data
            if key.startswith('nav'):
                assert j=={'nav0':5,'nav1':1,'nav2':0}[key]
                key+='-0/0'
            t,left,attempt,protocol,content,state,at=lab['cases'][key.split('-')[-1]][j]
            assert left==max(0,12-t)
            assert display==[f'第 {t} 秒',f'剩 {left} 秒',attempt,protocol,content,state,'待定' if at is None else f'{at} 秒']
            key+=':'+str(j)
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==284


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1501],TESTS,check)
