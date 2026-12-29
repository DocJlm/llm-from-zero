"""Match 1412 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part14_inline import sha,verify

REV='62eceba8af31bc13dafe7c6d800209bf85e4f452'
STEM='research/first-edition-review/part14l-goals-20261230'
TESTS=["tests/feature-circuit.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['torch'].startswith('2.8.0')
    assert lab['sse']=='1/5' and lab['loss']=='13/50' and lab['error']==['11/25','-2/25']
    assert lab['codes']==[['0','0','1'],['3/5','4/5','0']]
    assert lab['slopes']=={'1/4':[-1,0],'3/4':[1,2],'1':[1,2],'5/4':[1,2],'3/2':[1,2]}
    assert len(lab['cases'])==36 and len(site['states'])==148
    fmt=lambda v:format(float(v),'g')
    seen=set()
    for w,px,n,key,data in site['states']:
        assert n==1412
        seen.add((w,px,key))
        if key=='exercise':
            assert data==(px==17)
            continue
        kind,raw,mode=key.split('/')
        k,m=int(raw),int(mode)
        if kind=='A':
            assert k in [-40,10,60,110] and m in (0,1)
            t=F(k,100)
            x=F(1,2)+F(3,5)*t+m*F(11,25)
            y=F(4,5)*t-m*F(2,25)
            code=[max(v-F(1,2),0) for v in (x,y,(3*x+4*y)/5)]
            rows=[[x,y],[x-1,y],code]
            assert lab['cases'][key]==[list(map(float,r)) for r in rows]
            assert data==['('+', '.join(map(fmt,r))+')' for r in rows]
        else:
            assert kind=='B' and k in range(0,151,25) and m in range(4)
            q=F(k,100) if m!=3 else 0
            b=0 if q<=F(1,2) else 2*q-1
            values=[q,2*q,b,b if m!=2 else 0,0 if m==1 else q,[b-q,b,-q,0][m]]
            if not m:values.append(b-1)
            assert lab['cases'][key]==list(map(float,values))
            assert data==list(map(fmt,values))
    assert len(seen)==148


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1412],TESTS,check)
