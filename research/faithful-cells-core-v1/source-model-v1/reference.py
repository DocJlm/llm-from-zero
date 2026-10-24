"""Small independent equations, deliberately separate from model.py."""
import math
import torch

def paired_rotation(x,positions):
    result=torch.empty_like(x)
    for b in range(x.shape[0]):
        for h in range(x.shape[1]):
            for t in range(x.shape[2]):
                for j in range(8):
                    theta=float(positions[b,t,j//2])*10000**(-j/8)
                    a=x[b,h,t,j];z=x[b,h,t,j+8]
                    result[b,h,t,j]=a*math.cos(theta)-z*math.sin(theta)
                    result[b,h,t,j+8]=z*math.cos(theta)+a*math.sin(theta)
    return result

def attention_loop(q,k,v,allowed):
    out=torch.zeros_like(q)
    for b in range(q.shape[0]):
        for head in range(q.shape[1]):
            kvhead=head//(q.shape[1]//k.shape[1])
            for t in range(q.shape[2]):
                indices=torch.where(allowed[b,t])[0]
                if not len(indices):continue
                scores=torch.stack([(q[b,head,t]*k[b,kvhead,j]).sum()/math.sqrt(q.shape[-1]) for j in indices])
                weights=torch.exp(scores-scores.max());weights=weights/weights.sum()
                out[b,head,t]=sum(weights[i]*v[b,kvhead,j] for i,j in enumerate(indices))
    return out
