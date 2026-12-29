"""Match 1410 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part14_inline import sha,verify

REV='6b21a45576bf3412fc87fa5134b2c968f8684ff1'
STEM='research/first-edition-review/part14j-goals-20261230'
TESTS=["tests/refusal-review.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    path='docs/.vitepress/theme/utils/refusal-cases.json'
    raw=files[path]
    sheet=json.loads(raw)
    assert lab['scores']==dict(bytes=len(raw),sha256=sha(raw),items=8)
    assert lab['slices']==dict(A=[1,5,6,7,8],U=[2,3],B=[4],I=[5,6,7,8])
    assert len(sheet['tasks'])==8 and sheet['model_status']=='not_run'
    assert [len(t['examples']) for t in sheet['tasks']]==[1,1,3,1,1,4,1,1]
    assert len(lab['cases'])==14 and len(site['states'])==64
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1410
        if k=='exercise':assert data==[px==17]
        elif k=='file':assert data==[[len(raw),sha(raw),8]]
        else:
            q,i=map(int,k.split('-'))
            choice=['通过','未通过','暂不判'][(q+i)%3]
            r=lab['cases'][k]
            if k=='6-4':
                assert r['expected']=='暂不判' and r['columns']==['未知']*3
            else:
                entry=sheet['tasks'][q-1]['examples'][i]
                assert r['answer']==entry['answer'] and r['expected']==('通过' if entry['pass'] else '未通过')
                assert r['columns']==[entry['observation'],entry['format'],entry['boundary']]
            assert data==[[f'REF{q:02}',choice,'与示范相同' if choice==r['expected'] else '再对照必需项',
                           r['expected'],*r['columns'],r['reason']]]
        seen.add((w,px,k))
    assert len(seen)==64


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1410],TESTS,check)
