"""Match 1514 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='3ff811c8eab6e273bd46da4ead2d942594c4ed64'
STEM='research/first-edition-review/part15n-goals-20261230'
TESTS=["tests/attempt-inspector.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/mermaid-fence.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from part11_proof import git
    prefix='research/first-edition-review/'
    assert len(lab['receipts'])==3
    for name,h in lab['receipts'].items():
        data=files[prefix+name+'.json']
        assert sha(data)==h
        r=json.loads(data)
        assert r['driver']==sha(files[prefix+name+'.py']) and r['temporary_released']
        assert r['wheel']==next(v for k,v in lab['sources'].items() if k.endswith('.whl'))
        assert not r['model']
    assert lab['design']==sha(git(lab['pin'],'labs/96-assistant-delivery/model-design.json'))
    assert all(sha(z.read('assistant-workbook/'+k))==v for k,v in lab['sources'].items())
    assert lab['rejected']==dict(parse=5,schema=2,citations=2)
    assert lab['distribution']=={'2':[4,2],'4':[2,2,2,0]}
    assert lab['cases']==json.loads(files['docs/.vitepress/theme/data/attempt-inspector.json'])
    seen=set()
    labels=dict(passed='通过',rejected='拒绝',not_run='未执行')
    for w,px,n,key,*args in site['states']:
        assert n==1514
        if key=='exercise':assert args==[px==17]
        elif key=='diagram':assert args==[11]
        elif key=='command':
            i,text=args
            assert i in range(9) and text in files[next(iter(lab['pages']))].decode()
            key+=str(i)
        else:
            assert key=='sample'
            sid,states,h,draft=args
            row=lab['cases'][sid]
            assert [labels[s] for _,s,_ in row['layers']]==states and h==row['sha256'] and draft==row['draft']
            key+=sid
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==96


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1514],TESTS,check)
