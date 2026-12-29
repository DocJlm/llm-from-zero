"""Match 1310 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='ce0bf1d7f3c0eaa7b9464df105170eae2de1d69b'
STEM='research/first-edition-review/part13j-goals-20261230'
TESTS=["tests/stream-ending.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('inference-experiments/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part13-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert replay['archive']==lab['archive'] and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['manifest']==sha(files['research/first-edition-review/part13-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from io import BytesIO
    from zipfile import ZipFile
    assert replay['cpu']==lab['extra'] and len(lab['sources'])==6
    assert lab['widths']==[1,2,3,7,127,4096,'full']
    with ZipFile(BytesIO(files[lab['extra']['path']])) as cpu:
        for key,info in lab['bodies'].items():
            base='inference-cpu-record/'+key+'/'
            old=json.loads(cpu.read(base+'result.json'))
            body=cpu.read(base+'response.body')
            assert info==dict(body=sha(body),answer=sha(old['text'].encode()),status=old['status'])
            assert info['body']==old['saved_body_sha256']
            if key=='stream':
                assert len(body)==31593 and body.endswith(b'data: [DONE]\n\n')
                assert len(body.split(b'\n\n'))==131 and old['content_events']==126 and old['usage']['completion_tokens']==128
                assert 'f(1) = -1' in old['text'] and old['finish_reason']=='length'
            if key=='cancel':assert old['text']=='当然可以' and not old['server_cleanup_observed'] and old['usage'] is None
    assert set(lab['bodies'])=={'nonstream','stream','cancel'}
    assert len(site['links'])==4 and len(site['states'])==24
    page=files[next(iter(lab['pages']))].decode()
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1310
        if k=='exercise':assert data==[px==17]
        elif k=='command':
            idx,cmd=data
            assert idx==0 and cmd in page and '--enable-request-id-headers' in cmd and '--host 127.0.0.1' in cmd
        else:
            b,h=map(int,k.split('-'))
            assert b in (1,0) and h in (1,0)
            st='client_error' if not h else 'completed_length' if b else 'incomplete'
            assert lab['cases'][k]==dict(size=31592+b,events=129+b,done=bool(b),status=st,text=lab['bodies']['stream']['answer'])
            assert data==[[['少了空行','保留空行'][b],['少了末块','保留末块'][h],str(31592+b)+' B',str(129+b)+' 个',['否','是'][b],'length',st]]
        seen.add((w,px,k))
    assert len(seen)==24


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1310],TESTS,check)
