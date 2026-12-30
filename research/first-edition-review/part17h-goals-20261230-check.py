"""Match 1708 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='40c4a408be91466e09d98ea6c9549cd738fb35cd'
STEM='research/first-edition-review/part17h-goals-20261230'
TESTS=["tests/capability-project.test.mjs","tests/answer-pairs.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    assert [v['entries'] for v in z]==[538,6]
    path='research/first-edition-review/part17-answer-replay-20261230'
    r=json.loads(files[path+'.json'])
    assert r['released'] and lab['replay']==sha(files[path+'.json']) and r['driver']==sha(files[path+'.py'])
    assert [r[k] for k in ('attempts','steps','batches','selected_independent_steps','updates')]==[1120,50565,8787,42,0]
    assert not r['public_weights'] and all(t['current']==t['previous'] for t in r['records'])
    assert len(r['records'])==35 and sum(t['rows'] for t in r['records'])==1120
    tables={tuple(t['spec']):t['units'] for t in lab['cases']}
    scores={(m,s):nll for m,s,nll,_ in lab['scores']}
    assert len(tables)==36 and len(scores)==14
    sample=tables['lora-17081','train','copy']
    assert sample['question']['retention']==.5 and sample['both']['retention'] is None
    expected=dict(exercise=1,command=1,loss=14,unit=108,old=144,reset=1)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1708
        counts[w,px,key]+=1
        if key=='loss':assert args[2:]==[f'{v:.6f}' for v in scores[tuple(args[:2])]]
        elif key=='unit':
            row=tables[tuple(args[:3])][args[3]]
            assert args[4:]==[row['before'],row['after'],row['retention']]
        elif key=='old':assert args[4]==len(tables[tuple(args[:3])]['question'][args[3]])
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==1076 and len(site['links'])==4


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1708],TESTS,check)
