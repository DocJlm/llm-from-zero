"""Match 1401 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='54b017d020b665ee2ab66dc09b8c8e42684c7b79'
STEM='research/first-edition-review/part14a-goals-20261230'
TESTS=["tests/paper-review.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/task-weights.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('evaluation-reliability/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part14-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert replay['archive']==lab['archive'] and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['tests']==8 and replay['reader']==sha(files['research/first-edition-review/part14-reader-check.py'])
    assert replay['manifest']==sha(files['research/first-edition-review/part14-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    import re
    name='evaluation-reliability/labs/82-task-evaluation/'
    cases=[json.loads(l) for l in z.read(name+'cases.jsonl').splitlines()]
    answers=[json.loads(l) for l in z.read(name+'outputs.jsonl').splitlines()]
    page=files[next(iter(lab['pages']))].decode()
    blocks=[json.loads(x) for x in re.findall(r'^\x60{3}json\n(.*?)^\x60{3}$',page,re.M|re.S)]
    assert blocks==[cases[6]['messages'],cases[11]['messages'],answers[1]]
    assert lab['examples']=={'E07/authored-01':[True]*4,'E07/authored-02':[False,False,True,False],
                             'Q05/authored-03':[True]*3+[False],'E11/authored-04':[True]*4}
    assert len(lab['sources'])==23 and lab['completeWeightCases']==61 and lab['missingWeightCases']==976
    assert lab['finished']==[r['item_id'] for r in cases[:-1]]
    assert lab['passed']==['Q05','Q06','E11'] and lab['screen']==['Q01','Q05','Q06','E07','E11']
    assert replay['results']['sheet']['macro']=='2/9' and replay['results']['sheet']['micro']=='1/4'
    assert len(site['states'])==92 and len(site['links'])==2
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1401
        if k=='exercise':assert data==[px==17]
        elif k=='score':
            k,got=data
            t,m=map(int,k.split('-'))
            assert got==lab['scores'][k] and m in (0,1)
            assert got[-1]==(('甲领先' if t>=35 else '还无法排定名次') if m else ('乙领先' if t<24 else '甲领先' if t>24 else '两者同分'))
            if t==24 and not m:assert got[2:4]==['60%','60%']
        else:
            q,e=map(int,k.split('-'))
            pending=['Q06']*(q==2)+['E12']*e
            known=['Q05']+['Q06']*(q==0)+['E11']
            low=len(known)
            assert lab['cases'][k]==dict(pending=pending,eligible=known,graded=12-len(pending),low=low,high=low+(q==2))
            assert data==[[['原判通过','改判未过','暂不判'][q],['原判未过','暂不判'][e],'11 / 12','、'.join(pending) or '无',
                          str(low)+' / '+str(12-len(pending)),'、'.join(known),str(low)+' / 12'+(' 至 3 / 12' if q==2 else '')]]
        seen.add((w,px,k,len(data)))
    assert len(seen)==92


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1401],TESTS,check)
