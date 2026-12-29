"""Check theoretical bounds against exact arithmetic and Lab69's element addresses."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import math
from part11_proof import ROOT,digest,listings,save
from part12_bundle import record

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/12-training-systems/compute-and-bandwidth.md'
FIGURE='docs/public/images/training-systems/roofline-hypothetical.svg'


def cases(fn):
    rows=[]
    for p,b in product([F(1,2),1,2,4,8],[25,50,100,200,400]):
        stages=[(200_000_000,100_000_000),(2_000_000_000,10_000_000)]
        raw=[]
        for f,q in stages:
            peak=p*10**12
            bandwidth=b*10**9
            a,c=F(f,peak),F(q,bandwidth)
            answer=fn(f,q,int(peak),bandwidth)
            assert math.isclose(answer['compute_s'],float(a)) and math.isclose(answer['transfer_s'],float(c))
            assert answer['intensity_flop_per_byte']==f/q
            assert math.isclose(answer['lower_s'],float(max(a,c)))
            assert math.isclose(answer['roof_flop_s'],float(F(f,max(a,c))))
            raw.extend([a*10**6,c*10**6])
        total=sum(max(raw[i:i+2]) for i in [0,2])
        pooled=max(sum(raw[::2]),sum(raw[1::2]))
        loss=total-pooled
        assert loss==max(0,min(raw[1]-raw[0],raw[2]-raw[3]))
        rows.append([float(p),b,*map(float,raw),float(total),float(pooled),float(loss)])
    assert rows[12][2:]==[100,1000,1000,100,2000,1100,900]
    for j in range(4):
        for invalid in [0,-1]:
            args=[1]*4
            args[j]=invalid
            try:fn(*args)
            except ValueError:continue
            raise AssertionError(args)
    return rows


def addresses(r):
    data=r['groups'][-1]
    assert data['group']=='M' and len(data['programs'])==6
    a,b={},{}
    for row in data['reads']:
        if row['array']=='A':
            assert row['row']==row['raw_row']%5 and row['address']==row['row']*3+row['k']
            a.setdefault(row['address'],[]).append(row['program'])
        else:
            assert row['array']=='B' and row['col']==row['raw_col']%7 and row['address']==row['k']*7+row['col']
            b.setdefault(row['address'],[]).append(row['program'])
    assert set(a)==set(range(15)) and set(b)==set(range(21))
    assert a[0]==[0,2,4,5] and sorted(v['address'] for v in data['stores'])==list(range(35))
    counts=[sum(map(len,t.values())) for t in (a,b)]
    assert counts==[36,72]
    return dict(calls=counts,first=a[0],writes=35,readOnce=(len(a)+len(b)+35)*4,allReads=(sum(counts)+35)*4)


def exercises(fn):
    n=2_000_000
    separate,fused=[fn(2*n,q*n,2*10**12,200*10**9) for q in (28,12)]
    assert [row['intensity_flop_per_byte'] for row in (separate,fused)]==[1/14,1/6]
    assert [row['transfer_s'] for row in (separate,fused)]==[.00028,.00012]
    assert round(2**30*1000/10**11,4)==10.7374
    points=[fn(6*10**8,q,p*10**12,150*10**9) for q,p in [(200000000,3),(200000000,6),(50000000,3)]]
    assert [r['lower_s'] for r in points]==[1/750,1/750,1/3000]
    assert [r['roof_flop_s'] for r in points]==[.45e12,.45e12,1.8e12]
    for d in (64,128,256):
        r=fn(2*d**3,12*d*d,2*10**12,10**11)
        assert r['intensity_flop_per_byte']==d/6
    assert 128/12<20<128/6
    assert max(2,6)+max(8,1)==14 and max(2+8,6+1)==10
    assert 1/(F(1,5)+F(4,5)/4)==F(5,2)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    info,report=record(69)
    (scope,listing),=listings(PAGE,1)
    fn=scope['roofline_terms']
    exercises(fn)
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},listings=[listing],cases=cases(fn),
                   figure=digest(ROOT/FIGURE),addresses=addresses(report)))
