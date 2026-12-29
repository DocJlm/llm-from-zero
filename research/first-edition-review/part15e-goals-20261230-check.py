"""Match 1505 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='18416ef95fae4598ab5b32d683446865a33a2de9'
STEM='research/first-edition-review/part15e-goals-20261230'
TESTS=["tests/span-trail.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['tests']==6 and lab['artifacts']==55 and lab['checks']==[8,30,4] and len(site['links'])==2
    assert len(lab['sources'])==88 and all(sha(z.read('application-retrieval/'+k))==h for k,h in lab['sources'].items())
    assert lab['pools']==[[13,14,0],[13,13,0],[14,14,0],[17,17,0]]
    assert len(lab['scores'])==28 and lab['scores']['5/6']==[11,13,'\r\n','0d 0a']
    assert len(lab['cases'])==61 and sum(len(v['positions']) for v in lab['cases'].values())==157
    assert [d['chunks'] for d in lab['stages']]==[14,14,15,18]
    trail=json.loads(files['docs/.vitepress/theme/data/span-trail.json'])
    seen=set()
    for w,px,n,key,*data in site['states']:
        assert n==1505
        if key=='exercise':assert data==[px==17]
        else:
            i,got=data
            if key=='sample':
                a,b=i.split('/')
                l,r,raw,hexadecimal=lab['scores'][i]
                assert got==[f'[{a}, {b})',f'[{l}, {r})',json.dumps(raw,ensure_ascii=False),hexadecimal]
            elif key=='command':
                assert got in files[next(iter(lab['pages']))].decode()
                if i==0:assert sha((got+'\n').encode())==lab['listing']
            else:
                row=lab['cases'][key]
                a,b,l,r,h=row['positions'][i]
                assert sha(trail['raw'][row['file']].encode()[l:r])==h
                access='、'.join('教师' if g=='teacher' else '学习者' for g in row['allow']) or '无'
                assert got==[row['file'],f'[{a}, {b})',f'[{l}, {r})',str(b-a),str(r-l),access,f"检索文本共 {row['size']} 个码点"]
            key+=':'+str(i)
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==752


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1505],TESTS,check)
