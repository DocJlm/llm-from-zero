"""Match 1509 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='9f1bc1b3fcb1f6fcb19dc887e187f96efc409a94'
STEM='research/first-edition-review/part15i-goals-20261230'
TESTS=["tests/grounded-trace.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    stem='research/first-edition-review/part15-evidence-replay-20261230'
    receipt=files[stem+'.json']
    assert sha(receipt)==lab['cpu']
    cpu=json.loads(receipt)
    assert cpu['driver']==sha(files[stem+'.py']) and cpu['temporary_released']
    assert cpu['archive']==lab['archive'] and cpu['execution']['forward_calls']==0
    assert cpu['assembly']['identical']==94 and cpu['assembly']['tests']==8
    assert all(sha(z.read('application-retrieval/'+k))==v for k,v in lab['sources'].items())
    assert cpu['counts']==lab['counts'] and cpu['counts']['deliverable_responses']==0
    assert lab['budgets']['R22']==[359,[193,252,302,360],['E01','E02'],302]
    assert lab['spans']==16 and lab['examples']==6 and len(lab['cases'])==10
    assert lab['scores']==json.loads(files['docs/.vitepress/theme/data/grounded-trace.json'])
    assert len(lab['scores'])==16 and sum(bool(v['review']) for v in lab['scores'].values())==10
    seen=set()
    for w,px,n,key,*args in site['states']:
        assert n==1509
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            i,text=args
            assert i in range(4) and text in files[next(iter(lab['pages']))].decode()
            key+=str(i)
        elif key=='probability':
            case,row=args
            assert row==lab['cases'][case]
            key+=case
        else:
            assert key=='answer'
            fid,status,quotes,num=args
            row=lab['scores'][fid]
            assert status==row['status'] and quotes==[v['quote'] for v in row['citations']]
            assert num==(len(row['review']['claims']) if row['review'] else None)
            key+=fid
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==124


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1509],TESTS,check)
