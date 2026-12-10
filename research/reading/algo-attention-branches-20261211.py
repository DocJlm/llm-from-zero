"""Compare the backward graph in the fixed illustration with CPU derivatives at every input coordinate."""
from itertools import product
import json
from math import sqrt
from pathlib import Path

import torch

DTYPE=torch.float64
MASK=torch.tensor([[True,True,False],[True,True,True]])
COTANGENT=torch.tensor([[1.,-2.],[.5,1.]],dtype=DTYPE)


def forward(q,k,v):
    logits=(q@k.T)/sqrt(q.shape[1])
    p=logits.masked_fill(~MASK,float("-inf")).softmax(dim=1)
    return p,(p@v*COTANGENT).sum()


def check(v):
    q=torch.tensor([[1.,-1.],[.5,.25]],dtype=DTYPE)
    k=torch.tensor([[.3,-.7],[1.,.2],[-.5,.75]],dtype=DTYPE)
    args=[x.clone().requires_grad_() for x in (q,k,v)]
    p,loss=forward(*args)
    auto=torch.autograd.grad(loss,args)
    p=p.detach()
    dp=COTANGENT@v.T
    ds=p*(dp-(p*dp).sum(dim=1,keepdim=True))
    direct=(ds@k/sqrt(2),ds.T@q/sqrt(2),p.T@COTANGENT)
    delta=1e-5
    errors=[]
    for slot,(actual,wanted) in enumerate(zip(auto,direct,strict=True)):
        torch.testing.assert_close(actual,wanted,atol=2e-14,rtol=0)
        fd=torch.empty_like(wanted)
        for ij in product(*(range(n) for n in wanted.shape)):
            xs=[a.detach().clone() for a in args]
            xs[slot][ij]+=delta
            plus=forward(*xs)[1].item()
            xs[slot][ij]-=2*delta
            minus=forward(*xs)[1].item()
            fd[ij]=(plus-minus)/(2*delta)
        errors.append((actual-fd).abs().max().item())
    assert max(errors)<1e-8 and ds[0,2]==0
    return dict(dp=dp.tolist(),ds=ds.tolist(),dq=direct[0].tolist(),dk=direct[1].tolist(),dv=direct[2].tolist(),
                finite_difference_max_errors=errors)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    torch.set_num_threads(1)
    base=check(torch.tensor([[1.,0.],[0.,2.],[-1.,.5]],dtype=DTYPE))
    same=check(torch.tensor([[1.,0.]]*3,dtype=DTYPE))
    assert same["dv"]==base["dv"] and any(v!=0 for row in same["dv"] for v in row)
    assert max(abs(v) for key in ("dq","dk") for row in same[key] for v in row)<1e-14
    assert max(abs(v) for row in base["dq"] for v in row)>.01
    out=dict(torch=torch.__version__,device="cpu",valid_source_mask=MASK.tolist(),baseline=base,identical_values=same,
             coordinates_per_case=16,scope="Float64 eager reference with a fixed output gradient; no GPU kernel or timing.")
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(out,indent=2,allow_nan=False)+"\n").encode())
    print(base["finite_difference_max_errors"],same["finite_difference_max_errors"])
