"""Match 1512 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='742fc97aaee20568d1fd0ad7b096c324066554af'
STEM='research/first-edition-review/part15l-goals-20261230'
TESTS=["tests/recovery-choice.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/message-visibility.test.mjs","tests/mermaid-fence.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    stem='research/first-edition-review/part15-control-replay-20261230'
    receipt=files[stem+'-94.json']
    assert sha(receipt)==lab['cpu']
    cpu=json.loads(receipt)
    assert cpu['driver']==sha(files[stem+'.py']) and cpu['released'] and cpu['archive']==lab['archive']
    assert len(cpu['result']['scenarios'])==52 and cpu['result']['artifacts']==lab['artifacts']==1251
    assert all(sha(z.read('assistant-workbook/'+k))==v for k,v in lab['sources'].items())
    assert lab['workers']=={'73':35,'0':30,'2':25} and lab['assemblies']==15
    assert lab['verified']==dict(events=271,states=47,failed_authority=5)
    assert lab['cas']==[1,0] and lab['rollback'] and lab['exit_code']==73
    assert lab['judgments']==dict(supported=27,unsupported=1,not_delivered=24)
    assert lab['cases']==json.loads(files['docs/.vitepress/theme/data/recovery-choice.json'])
    seen=set()
    for w,px,n,key,*args in site['states']:
        assert n==1512
        if key=='exercise':assert args==[px==17]
        elif key=='diagram':assert args==[7]
        elif key=='command':
            i,text=args
            assert i in range(6) and text in files[next(iter(lab['pages']))].decode()
            key+=str(i)
        elif key=='choice':
            sid,selected,answer,counts=args
            c=lab['cases'][sid]
            choice={'ready':0,'prepared':1,'dispatched':5 if c['profile']=='opaque' else 2,'accepted':3,'terminal':4}
            assert selected in range(6) and choice[c['phase']]==answer
            assert counts==[f'{i} → {j}' for i,j in zip(c['before'],c['after'],strict=True)]
            key+=sid+str(selected)
        elif key=='trace':
            sid,events=args
            assert events==next(t for t in lab['scores']['traces'] if t['case']==sid)['events']
            key+=sid
        else:
            assert key=='message'
            mode,note,fold,count,num,hashval=args
            assert dict(mode=mode,note=note,count=count,bytes=num,sha256=hashval) in lab['scores']['runs']
            key+=mode+note+str(fold)
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==408


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1512],TESTS,check)
