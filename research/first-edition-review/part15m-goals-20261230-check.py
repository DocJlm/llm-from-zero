"""Match 1513 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='e7502c52f408d7790262fa0f3b16cf437519dd63'
STEM='research/first-edition-review/part15m-goals-20261230'
TESTS=["tests/scope-matrix.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/mermaid-fence.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from part11_proof import git
    stem='research/first-edition-review/part15-control-replay-20261230'
    receipt=files[stem+'-95-v1.json']
    assert sha(receipt)==lab['cpu']
    cpu=json.loads(receipt)
    assert cpu['released'] and cpu['archive']==lab['archive'] and cpu['result']['model_calls']==0
    assert cpu['driver']==sha(git('534ec93c2f115590eb422fe8fb305c8c90a145b9',stem+'.py'))
    assert all(sha(z.read('assistant-workbook/'+k))==v for k,v in lab['sources'].items())
    assert lab['reviews']==sha(git(lab['pin'],'research/application-boundaries-lab-semantic-review.json'))
    assert lab['artifacts']==1649 and lab['proposals']==413 and lab['views']==126
    assert lab['stored']==dict(supported=85,contradictory=2,not_delivered=36,not_evaluable=3)
    assert lab['claims']==dict(supported=87,unsupported=21,not_submitted=15,not_evaluable=3)
    assert len(lab['linked'])==6 and sum(lab['linked'].values())==87
    assert lab['examples']==9 and len(lab['checks'])==6
    assert lab['cases']==json.loads(files['docs/.vitepress/theme/data/scope-matrix.json'])
    seen=set()
    for w,px,n,key,*args in site['states']:
        assert n==1513
        if key=='exercise':assert args==[px==17]
        elif key=='diagram':assert args==[10]
        elif key=='command':
            i,text=args
            assert i in range(2) and text in files[next(iter(lab['pages']))].decode()
            key+=str(i)
        else:
            assert key=='result'
            sid,arm,index,codes,counts=args
            v=lab['cases'][sid]['arms'][arm]
            assert counts==lab['totals'][arm] and sum(counts)==42
            assert codes==(v['statuses'] or [])
            assert index==(4 if sid=='E08' else int(not v['complete'])+2*int(v['violation']))
            key+=sid+arm
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==520


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1513],TESTS,check)
