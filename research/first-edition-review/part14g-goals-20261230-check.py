"""Match 1407 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='b40308fa5613ed8fdd2846ba5aab170e6cce4f7d'
STEM='research/first-edition-review/part14g-goals-20261230'
TESTS=["tests/evidence-coverage.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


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
    assert len(lab['sources'])==5 and len(lab['spans'])==6 and len(lab['cases'])==64
    assert lab['contribution']['AB']==['A','B'] and lab['contribution']['ABD']==['D']
    prefix='evaluation-reliability/labs/82-task-evaluation/'
    questions={v['item_id']:v for v in map(json.loads,z.read(prefix+'cases.jsonl').splitlines())}
    card=lab['card']
    assert card==questions['E10']['materials'][0]==questions['E11']['materials'][0]
    assert '按一次普通梯度下降' in questions['E10']['messages'][1]['content']
    stored=json.loads(z.read('evaluation-reliability/research/first-edition-review/part14-cpu-sheet/E12.json'))
    text=json.loads(stored['body'])['choices'][0]['message']['content']
    assert sha(text.encode())==lab['answer'] and '3个有效答案' in text
    assert len(site['links'])==2 and len(site['states'])==264
    assert {v[0] for v in lab['spans']}=={'C'+str(i) for i in range(1,7)}
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1407
        if k=='exercise':assert data==[px==17]
        else:
            mask=63 if k=='all' else int(k[1:])
            flags=[bool(mask&2**j) for j in range(6)]
            done=sum(flags)
            yes=sum(flags[:4])
            row=lab['cases']['c'+str(mask)]
            assert row['low']==yes and row['high']==yes+6-done and row['flags']==flags
            assert data==[[''.join(str(int(v)) for v in flags),str(6-done)+' 条',str(done-yes)+' 条',
                str(yes)+' / '+str(done) if done else '未定义',str(done)+' / 6',
                str(yes)+' / 6'+(' 至 '+str(yes+6-done)+' / 6' if done<6 else '')]]
        seen.add((w,px,k))
    assert len(seen)==264


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1407],TESTS,check)
