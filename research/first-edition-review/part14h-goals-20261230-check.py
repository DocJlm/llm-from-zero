"""Match 1408 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part14_inline import sha,verify

REV='bc4b91dc055daeabcd07df353f5c5b8732f87c94'
STEM='research/first-edition-review/part14h-goals-20261230'
TESTS=["tests/confidence-buckets.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['brier']=='87/400' and len(lab['cases'])==22 and len(site['states'])==112
    assert lab['listing']['output']==['1 [0.499755859375, 0.5] 1','4 [0.5, 0.5] 0']
    assert lab['scores']['4']['ece']==.175 and lab['scores']['2']['ece']==.125
    flags=[1,2,4,4,6,6,8,9]
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1408
        if k=='exercise':assert data==[px==17]
        elif k=='bucket':
            size,got=data
            r=lab['scores'][size]
            assert got[0:2]==[size,f"{r['ece']:.3f}"]
            assert len(got[2])==int(size) and len(got[3])==sum(row[1]>0 for row in r['rows'])
            assert sum(v[2]=='无样本' for v in got[2])==sum(row[1]==0 for row in r['rows'])
            for xy,(_,num,x,y) in zip(got[3],(r for r in r['rows'] if r[1]),strict=True):
                assert xy==[38+200*x,228-200*y,38+200*x,228-200*x,38+200*x,228-200*y]
            k='bucket-'+size
        else:
            strict,t=map(int,k.split('-'))
            ids=[i for i,s in enumerate(flags,1) if s>=t+strict]
            wrong=sum(i in (1,3,5) for i in ids)
            assert lab['cases'][k]==dict(ids=ids,errors=wrong,risk=str(F(wrong,len(ids))) if ids else None)
            assert data[0][:3]==[['至少达到','严格高于'][strict],f'{t/10:.1f}',[f'CAL{i:02}' for i in ids]]
            suffix=f'为 {wrong}/{len(ids)}' if ids else '未定义（没有接受项）'
            assert data[0][3]==f'覆盖率 {len(ids)}/8，接受项中的错误比例{suffix}。'
        seen.add((w,px,k))
    assert len(seen)==112


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1408],TESTS,check)
