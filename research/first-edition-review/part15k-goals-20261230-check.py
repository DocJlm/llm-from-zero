"""Match 1511 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='a7d1eefb53c01a299494b70332b0a6977d177cd0'
STEM='research/first-edition-review/part15k-goals-20261230'
TESTS=["tests/control-ledger.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/mermaid-fence.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    stem='research/first-edition-review/part15-control-replay-20261230'
    receipt=files[stem+'-93.json']
    assert sha(receipt)==lab['cpu']
    cpu=json.loads(receipt)
    assert cpu['driver']==sha(files[stem+'.py']) and cpu['released'] and cpu['archive']==lab['archive']
    assert cpu['result']['tests']==7 and cpu['result']['per_run_times_checked']==70
    assert all(sha(z.read('assistant-workbook/'+k))==v for k,v in lab['sources'].items())
    assert lab['totals']==dict(events=157,messages=147,decisions_started=147,tool_attempts_started=81,
        tool_body_calls=75,tool_body_returns=75,observations_accepted=67,retry_attempts_started=3,replays=3)
    assert lab['scores']==json.loads(files['docs/.vitepress/theme/data/control-ledger.json'])
    assert len(lab['scores'])==12 and len(lab['cases'])==40 and sum(lab['costs'])==4880
    assert sum(a!=b for _,_,a,b in lab['truth'])==2
    assert len(site['links'])==2 and len(lab['answers'])==3
    seen=set()
    for w,px,n,key,*args in site['states']:
        assert n==1511
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            i,text=args
            assert i in range(4) and text in files[next(iter(lab['pages']))].decode()
            key+=str(i)
        elif key=='diagram':assert args==[8]
        else:
            assert key=='event'
            item,actual,code,end=args
            sid,i=item.split('/')
            i=int(i)
            steps=lab['scores'][sid]['steps']
            current=steps[i]
            before=steps[i-1]['counts'] if i else [0]*9
            assert actual==[[n,n-b] for b,n in zip(before,current['counts'],strict=True)]
            assert lab['cases'][item]==current['counts'] and code==current['code']
            assert end==(i+1==len(steps) or not steps[i+1]['processed'])
            key+=item
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==184


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1511],TESTS,check)
