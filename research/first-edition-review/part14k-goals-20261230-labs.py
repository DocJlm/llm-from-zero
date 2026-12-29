from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/14-evaluation-reliability/observing-and-intervening.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from itertools import product
from part11_proof import listings
import math
import torch
from torch import nn
from torch.nn import functional as fn
torch.set_num_threads(1)
assert torch.__version__.startswith('2.8.0')
(env,code),=listings(PAGE,1)
assert code['output']==['a 1.354424 2 2','c 1.354424 2 0']
train,control=env['train'],env['control']
assert train==[(1,1),(-1,-1)] and control==[(1,-1),(-1,1)]
X=torch.tensor(train+control,dtype=torch.float64)
y=(X[:,0]>0).double()
traces=[]
for col in [0,1]:
    v=torch.zeros((),dtype=torch.float64,requires_grad=True)
    trace=[]
    for _ in range(8):
        loss=fn.binary_cross_entropy_with_logits(v*X[:2,col],y[:2])
        grad,=torch.autograd.grad(loss,v)
        trace.append([float(loss.detach()),float(grad)])
        with torch.no_grad():
            v.sub_(grad*.5)
    assert math.isclose(float(v.detach()),env['w'],abs_tol=1e-14)
    assert ((v*X[:,col]>0).double()==y).tolist()==[True,True,col==0,col==0]
    traces.append(trace)
assert traces[0]==traces[1] and all(x[0]>y[0] for x,y in zip(traces[0],traces[0][1:]))


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.layer=nn.Identity()
        self.register_buffer('readout',torch.tensor([[2.,1.,0.],[0.,0.,0.]],dtype=torch.float64))

    def forward(self,x):
        h=self.layer(x[:,[0,0,1]])
        return fn.linear(h,self.readout)


model=Net().eval()
original=model(X)
assert original.argmax(1).tolist()==[0,1,0,1]
basis={(s,s,t) for s,t in train+control}
assert len(basis)==4
cases={}
with torch.no_grad():
    for state in product([-1,0,1],repeat=3):
        delivered=[]
        def change(layer,args,result):
            assert result.tolist()==[[-1.,-1.,-1.]]
            result=result.clone()
            result[0]=result.new_tensor(state)
            delivered.append(result.tolist())
            return result
        hook=model.layer.register_forward_hook(change)
        try:
            logits=model(X[1:2])[0]
        finally:
            hook.remove()
        assert len(delivered)==1 and torch.equal(model(X),original)
        d=2*state[0]+state[1]
        assert logits.tolist()==[d,0]
        cases[','.join(map(str,state))]=dict(score=d,change=d+3,recovery=str(F(d+3,6)),natural=state in basis,
            reference=state==(1,1,1),leader='A' if d>0 else 'B' if d<0 else '平局')
example=json.loads(page.split('\x60\x60\x60json\n')[1].split('\x60\x60\x60')[0])
patched=cases[','.join(map(str,example['patched_h']))]
assert patched['score']==example['raw_scores']['patched_D']==1
assert patched['recovery']==example['recovery']['exact_value']=='2/3'
assert not patched['natural'] and not example['natural_state_membership']
assert (F(1,2)+F(1,10))/2==F(3,10) and F(2,2+10)==F(1,6)
assert F(5+3,6)==F(4,3) and F(-5+3,6)==-F(1,3)
p=torch.softmax(torch.tensor([[math.log(2),0.,0.],[math.log(2),0.,math.log(6)]],dtype=torch.float64),dim=1)
assert math.isclose(p[0,0].item(),.5) and math.isclose(p[1,0].item(),2/9)
value=torch.tensor([[0.,2.],[4.,0.]])
weight=torch.tensor([.75,.25])
assert (weight @ value).tolist()==[1.,1.5] and (weight*value[:,0]).tolist()==[0.,1.]
assert float(value[1,0])==4.
extras=dict(torch=torch.__version__,code=code,gradient_trace=traces[0],final_weight=env['w'],restored=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
