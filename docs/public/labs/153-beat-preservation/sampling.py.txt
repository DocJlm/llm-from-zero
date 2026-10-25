"""Fixed forward-time Euler path; explicit streams, no classifier-free guidance."""
import torch
import checkpoint as ck

GRID=[i/32 for i in range(33)]
def request_generator(seed,rid):return torch.Generator().manual_seed(seed+500003+rid*1009)
@torch.no_grad()
def batch_sample(model,conditions,ids,seed,counts):
    model.eval();encoded=model.encode_conditions(conditions);counts['encode_calls']+=1
    x=torch.stack([torch.randn(200,4,generator=request_generator(seed,rid)) for rid in ids])
    for i in range(32):
        time=torch.full((len(ids),),GRID[i]);v=model.velocity(x,time,encoded);counts['velocity_calls']+=1
        x=x+v*(GRID[i+1]-GRID[i])
    ck.require(bool(torch.isfinite(x).all()),'finite sampled controls');return x*model.scales
