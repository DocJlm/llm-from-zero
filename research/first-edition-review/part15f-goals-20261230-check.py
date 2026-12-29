"""Match 1506 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='7f5b1f58f588e37c40b4f84d0f12ae504ff676a0'
STEM='research/first-edition-review/part15f-goals-20261230'
TESTS=["tests/bm25-terms.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['tests']==6 and lab['artifacts']==136 and len(lab['scans'])==36
    assert len(lab['sources'])==236 and all(sha(z.read('application-retrieval/'+k))==h for k,h in lab['sources'].items())
    assert lab['outputs'][0][0]=='3 5' and lab['outputs'][1]==['D1 1.215584','D2 1.133093','D4 0.313874']
    assert lab['scores']['private-before-learner']==lab['scores']['private-after-learner']
    assert len(lab['cases'])==72 and len(lab['scores'])==4 and len(site['links'])==2
    assert [r['doc'] for r in lab['cases']['3/1/1']['ranked']]==['D1','D2','D4']
    seen=set()
    for w,px,n,key,*data in site['states']:
        assert n==1506
        if key=='exercise':assert data==[px==17]
        elif key=='command':
            i,text=data
            assert text in files[next(iter(lab['pages']))].decode()
            if i in (0,2):assert sha((text+'\n').encode())==lab['snippets'][i//2]
            key+=str(i)
        elif key.startswith('private-'):
            N,average,df,docs=lab['scores'][key]
            assert data==[[str(N),average,str(df),*[value for _,value in docs]]]
        else:
            group=lab['cases'][key]
            assert group['q']==[t for i,t in enumerate(('更新','次数','学习率')) if int(key[0])&(1<<i)]
            assert data==[[[r['doc'],'B = '+r['normalizer'],r['total'],*[t+' '+r['parts'][t] for t in group['q']]] for r in group['ranked']]]
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==320


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1506],TESTS,check)
