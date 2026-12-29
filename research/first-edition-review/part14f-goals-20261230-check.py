"""Match 1406 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='dbecc081287a97840159e6f09232c20395d93afd'
STEM='research/first-edition-review/part14f-goals-20261230'
TESTS=["tests/judge-order.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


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
    assert lab['plan']==sha(files['docs/.vitepress/theme/utils/judge-plan-source.json']) and len(lab['sources'])==7
    assert len(lab['groups']['order'])==8 and len(lab['groups']['repeat'])==16
    assert sum('J01-BA-1' in pair for group in lab['groups'].values() for pair in group)==2
    assert len(site['links'])==2 and len(site['states'])==108
    counts=lab['scores']
    assert counts['slots']==32 and counts['bytes']==45611
    assert len(lab['cases'])==25
    assert sum(case[-1]=='1 / 1' for case in lab['cases'].values())==3
    assert sum(case[-1]=='0 / 1' for case in lab['cases'].values())==6
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1406
        if k=='exercise':assert data==[px==17]
        elif k=='plan':assert data==[[counts['bytes'],counts['sha256'],32]]
        else:
            a,b=map(int,k.split('-'))
            left=['O01','O02','平局','无法判断','解析失败'][a]
            right=['O02','O01','平局','无法判断','解析失败'][b]
            complete=a<=2 and b<=2
            assert data==[lab['cases'][k]]
            assert data[0][2:4]==[left,right]
            assert data[0][-1]==('未定义' if not complete else '1 / 1' if left==right else '0 / 1')
        seen.add((w,px,k))
    assert len(seen)==108


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1406],TESTS,check)
