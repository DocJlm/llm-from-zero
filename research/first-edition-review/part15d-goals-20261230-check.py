"""Match 1504 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='981a01021eb9faca9551ecb207d139394f7ff475'
STEM='research/first-edition-review/part15d-goals-20261230'
TESTS=["tests/tool-history.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/card-inputs.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['tests']==6 and len(lab['sources'])==161 and len(site['links'])==2
    assert all(sha(z.read('application-retrieval/'+k))==v for k,v in lab['sources'].items())
    assert lab['categories']==dict(sources=7,cases=35,raw=73,fault_diagnostics=35)
    assert lab['reader_versions']==[lab['sources']['labs/86-limited-tools/'+s+'replay.py'] for s in ('results/reference-v1/sources/','')]
    assert lab['separator_check']==[[32,1,'read'],[8232,2,'JSONDecodeError']]
    assert lab['bounds']=={'999':['succeeded',1],'1000':['unknown',0],'1001':['unknown',0]}
    assert lab['cases']=={r['id']:r for r in json.loads(files['docs/.vitepress/theme/data/tool-history.json'])}
    assert lab['scores']==json.loads(files['docs/.vitepress/theme/data/card-inputs.json'])['rows']
    assert len(lab['cases'])==35 and sum(len(d['events']) for d in lab['cases'].values())==73
    assert [sum(r['events'][-1]['after'][i] for r in lab['cases'].values()) for i in range(6)]==[60,32,31,29,26,2]
    seen=set()
    for w,px,n,key,*data in site['states']:
        assert n==1504
        if key=='exercise':assert data==[px==17]
        else:
            j,actual=data
            if key=='card':
                a,b=divmod(j,2)
                for line,num in zip(actual,[0,2*a,b,2*a+b],strict=True):
                    r=lab['scores'][num]
                    assert line==[r['card_id'],r['version'],f"查卡 {r['calls']} 次",r['code'],r['status']]
            elif key=='command':
                assert actual in files[next(iter(lab['pages']))].decode()
                if j in (1,3):assert sha((actual+'\n').encode())==lab['snippets'][j//2]
            else:
                e=lab['cases'][key]['events'][j]
                assert actual[:2]==[e['code'],e['call'] or '未记录'] and actual[4]==(e['identity'] or '未分配')
                assert actual[5:-1]==[f'{v} → {u}' for v,u in zip(e['before'],e['after'],strict=True)]
            key+=':'+str(j)
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==328


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1504],TESTS,check)
