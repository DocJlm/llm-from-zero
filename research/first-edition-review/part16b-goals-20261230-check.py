"""Match 1602 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='5338e151e10e1e688f311053accb3e4289f76dc5'
STEM='research/first-edition-review/part16b-goals-20261230'
TESTS=["tests/vit-patch-grid.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    name='research/first-edition-review/part16-vision-replay-20261230'
    receipt=files[name+'.json']
    assert sha(receipt)==lab['cpu']
    cpu=json.loads(receipt)
    assert cpu['released'] and cpu['driver']==sha(files[name+'.py']) and cpu['archive']==lab['archive']
    assert all(sha(z.read('vision-alignment/'+k))==v for k,v in lab['sources'].items())
    assert lab['arrays']==dict(completed=43,rejected=20,arrays=75,blocks=48,positions=36,head_matrices=32,matrix_entries=2528,encoded_images=8)
    assert lab['cases']==json.loads(files['docs/.vitepress/theme/data/vit-patch-grid.json'])
    raw=json.loads(files['docs/.vitepress/theme/data/visual-sequence-examples.json'])
    assert lab['history']==raw['report']['sha256']
    assert lab['intervention']['patch']==[6,6]
    assert len(lab['cases'])==7
    seen=set()
    def same(a,b):
        assert len(a)==len(b) and all(abs(x-y)<=5.01e-7 for x,y in zip(a,b))
    for w,px,n,key,*args in site['states']:
        assert n==1602
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            i,text=args
            assert i in range(2) and text in files[next(iter(lab['pages']))].decode()
            key+=str(i)
        elif key=='vit':
            sid,layer,action,patch,got=args
            grid=lab['cases'][sid]
            a=grid['layers'][layer]
            if action=='coordinate':expected=grid['cols']*6+6
            elif action=='move':expected=len(a)-2 if w==320 else grid['cols']*7+7
            else:
                assert action=='largest'
                expected=a[1:].index(max(a[1:]))
            assert patch==expected and abs(float(got[0])-a[patch+1])<=5.01e-9
            same([float(got[1]),float(got[2])],[sum(a[1:]),a[0]])
            key+=sid+layer+action
        else:
            sid=args[0]
            row=next(r for r in raw[key] if r['id']==sid)
            if key=='patch':
                _,i,j,patch,projection=args
                same(row['images'][i]['patches'][j],patch)
                same(row['images'][i]['projection'][j],projection)
                key+=sid+str(i)+'/'+str(j)
            elif key=='position':
                _,j,vec=args
                same(sum(row['grid'],[])[j],vec)
                key+=sid+str(j)
            else:
                assert key=='attention'
                _,i,l,h,q,k,prob,size=args
                a=row['images'][i]['layers'][l][h]['probabilities']
                assert abs(float(prob.split()[1])-a[q][k])<=5.01e-7 and size==len(a)**2
                key+=sid+str(i)+str(l)+str(h)
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==644


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1602],TESTS,check)
