"""Match 1510 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='2b771fd6bd697daefe54cce0de136040e76e87ff'
STEM='research/first-edition-review/part15j-goals-20261230'
TESTS=["tests/retrieval-audit.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/paired-page-hits.test.mjs","tests/evidence-slots.test.mjs","tests/recall-denominator.test.mjs","tests/precision-steps.test.mjs","tests/rank-gain.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    stem='research/first-edition-review/part15-evidence-replay-20261230'
    receipt=files[stem+'.json']
    assert sha(receipt)==lab['cpu']
    cpu=json.loads(receipt)
    assert cpu['driver']==sha(files[stem+'.py']) and cpu['temporary_released']
    assert cpu['archive']==lab['archive'] and cpu['execution']['forward_calls']==0
    assert cpu['evaluation']['identical']==14 and cpu['evaluation']['tests']==8 and cpu['bindings']==68
    assert all(sha(z.read('application-retrieval/'+k))==v for k,v in lab['sources'].items())
    assert lab['ordered']==150 and lab['math_rows']==17 and lab['controls']==lab['invalid']==24
    assert lab['aggregate']['macro_recall']['fraction']=='5/6' and lab['aggregate']['micro_recall']['fraction']=='3/4'
    assert lab['outputs'][2][-1]=='3 5/9' and lab['outputs'][3][-1]=='2 5/6'
    assert lab['responses']['manually_reviewed']==10 and lab['responses']['manual_accept']==7
    rows=lab['scores']['rows']
    assert rows==json.loads(files['docs/.vitepress/theme/data/retrieval-audit.json'])
    assert len(rows)==13 and len(lab['cases'])==33 and len(site['links'])==2
    seen=set()
    for w,px,n,key,*args in site['states']:
        assert n==1510
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            i,text=args
            assert i in range(4) and text in files[next(iter(lab['pages']))].decode()
            key+=str(i)
        elif key=='case':
            cid,ranks,ids,count=args
            case=rows[cid.split('/')[0]]
            assert count==len(case['answers']) and ids==(case['groups']['packet_registry'] or [])
            output=[]
            for v in lab['cases'][cid].values():
                line='精度 '+v['precision']+' · 召回 '+(v['recall'] or '无定义')+' · RR '+v['rr']
                output.append([v['ids'] or ['空榜'],line])
            assert ranks==output
            key+=cid
        else:
            k,score=args
            group=dict(overlap='pairs',slots='slots',mean='means',steps='steps',gains='boards')[key]
            assert lab['scores'][group][k]==score
            key+=k
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==384


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1510],TESTS,check)
