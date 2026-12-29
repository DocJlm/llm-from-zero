from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/14-evaluation-reliability/features-and-circuits.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

import torch
torch.set_num_threads(1)
assert torch.__version__.startswith('2.8.0')
assert '<FeatureCircuit coefficients />' in page and '<FeatureCircuit />' in page
D=((1,0),(0,1),(F(3,5),F(4,5)))
x=(1,0)
def dot(a,b):
    return sum(t*u for t,u in zip(a,b,strict=True))

def subtract(a,b):
    return tuple(t-u for t,u in zip(a,b,strict=True))

def decode(f):
    return tuple(dot(f,row) for row in zip(*D))

def pre(h):
    return tuple(dot(col,h)-F(1,2) for col in D)

def encode(h):
    return tuple(max(0,v) for v in pre(h))

assert all(dot(col,col)==1 for col in D)
assert pre(x)==(F(1,2),-F(1,2),F(1,10))
f=encode(x)
recon=decode(f)
error=subtract(x,recon)
assert f==(F(1,2),0,F(1,10)) and recon==(F(14,25),F(2,25))
assert error==(F(11,25),-F(2,25))
sse=dot(error,error)
assert sse==F(1,5) and sum(f)==F(3,5) and sum(v!=0 for v in f)==2
assert sse+sum(f)/10==F(13,50) and sse/2+sum(f)/10==F(4,25)
fa,fb=(0,0,1),(F(3,5),F(4,5),0)
assert decode(fa)==decode(fb)==D[2] and sum(fa)==1 and sum(fb)==F(7,5)
assert tuple(2*t*F(1,2) for t in D[2])==D[2] and sum(fa)>F(1,2)
for lam,want,cost in [(F(1,5),F(9,10),F(19,100)),(2,0,1),(3,0,1)]:
    t=max(0,1-F(lam,2))
    assert t==want and (1-t)**2+lam*t==cost
    assert min((1-F(j,100))**2+lam*F(j,100) for j in range(201))==cost
delta=(0,F(1,100))
assert dot(delta,delta)==F(1,10000) and dot((0,100),delta)==1

cases={}
for k in [-40,10,60,110]:
    c=F(k,100)
    for keep in [True,False]:
        start=x if keep else recon
        h=tuple(t+(c-f[2])*u for t,u in zip(start,D[2]))
        assert subtract(h,decode((f[0],0,c)))==(error if keep else (0,0))
        change=subtract(h,x)
        if c==f[2]:assert (h==x)==keep
        if k==60 and keep:
            assert change==(F(3,10),F(2,5)) and encode(h)==(F(4,5),0,c)
        if c<0:assert encode(h)[2]==0
        cases[f'A/{k}/{int(keep)}']=[list(map(float,z)) for z in (h,change,encode(h))]

slopes={}
for i in range(7):
    input_q=F(i,4)
    for mode in range(4):
        q=0 if mode==3 else input_q
        a=2*q
        b=max(0,a-1)
        add=b if mode!=2 else 0
        sub=0 if mode==1 else q
        y=add-sub
        if mode==0:
            assert y==abs(q-F(1,2))-F(1,2) and b-1-y==q-1
        row=[q,a,b,add,sub,y]+([b-1] if mode==0 else [])
        cases[f'B/{25*i}/{mode}']=list(map(float,row))
    if i>0 and i!=2:
        v=torch.tensor(float(input_q),dtype=torch.float64,requires_grad=True)
        b0=torch.relu(2*v-1)
        s=torch.autograd.grad(b0-v,v,retain_graph=True)[0].item()
        t=torch.autograd.grad(b0-1,v)[0].item()
        assert (s,t)==((-1,0) if i<2 else (1,2))
        slopes[str(input_q)]=[s,t]
assert [cases[f'B/100/{mode}'][5] for mode in range(4)]==[0,1,-1,0]
assert cases['B/75/0'][-2:]==[-.25,-.5]
assert cases['B/0/0'][5]==0 and cases['B/100/0'][5]-slopes['1'][0]==-1
extras=dict(torch=torch.__version__,slopes=slopes,sse=str(sse),loss=str(sse+sum(f)/10),
            error=list(map(str,error)),codes=[list(map(str,z)) for z in (fa,fb)])
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
