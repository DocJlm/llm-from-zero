"""Match 1405 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='c9cb9a9364b667ffdcd52c59089281ba3dd52a86'
STEM='research/first-edition-review/part14e-goals-20261230'
TESTS=["tests/source-resample.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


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
    from itertools import product
    assert len(lab['sources'])==7 and lab['spread']==['59/132','1/12']
    assert lab['itemR7']==['-41/80','307/480'] and lab['groupR7']==['-27/40','227/360']
    assert lab['missing']==['-1/10','0','1/10','1/5','3/10'] and lab['se2']==['0','1/4']
    result=json.loads(z.read('evaluation-reliability/research/retention-review-statistical-check-v2.json'))
    assert [result['paired_metrics'][key]['net_accuracy_change']['fraction']
            for key in ['old','new','pooled_micro','macro_equal_task_weight']]==['-1/12','3/4','1/8','1/3']
    assert len(site['states'])==116 and len(site['links'])==2
    assert set(lab['cases'])=={''.join(k) for k in product('123',repeat=3)}
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1405
        if k=='exercise':assert data==[px==17]
        elif k=='restored':assert data==[['-1 ÷ 4','-1/4','-1/2']]
        else:
            a,b,c=[k.count(str(i)) for i in (1,2,3)]
            count=2*a+b+3*c
            total=a-b+2*c
            item=str(F(total,count))
            group=str(F(3*a-6*b+4*c,18))
            row=lab['cases'][k]
            assert row['item']==item and row['group']==group
            parts=['+1、0','-1','+1、+1、0']
            means=['1/2','-1','2/3']
            assert data==[[*['g'+i for i in k],'、'.join(parts[int(i)-1] for i in k),
                          str(total)+' ÷ '+str(count),item,'、'.join(means[int(i)-1] for i in k),group]]
        seen.add((w,px,k))
    assert len(seen)==116


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1405],TESTS,check)
