"""Small original calculations for normalization, z-loss and parameter averaging."""
from __future__ import annotations

import math
from collections.abc import Mapping

import torch
from torch.nn import functional as F


def rms_norm(x: torch.Tensor, gain: torch.Tensor, eps: float = 1e-6) -> torch.Tensor:
    if x.shape[-1] != gain.numel() or gain.ndim != 1 or eps <= 0:
        raise ValueError('one gain per normalized coordinate and positive epsilon required')
    return x * torch.rsqrt(x.square().mean(dim=-1, keepdim=True) + eps) * gain


def query_example(q: torch.Tensor, gain: torch.Tensor, *, per_head: bool):
    """Two Q heads read one shared KV head; no trained model or performance claim."""
    if tuple(q.shape) != (4,) or tuple(gain.shape) != (4,):
        raise ValueError('this worked example uses two heads with two coordinates each')
    if per_head:
        normalized = q.view(2,2) * torch.rsqrt(q.view(2,2).square().mean(-1,keepdim=True)+1e-6) * gain.view(2,2)
    else:
        normalized = rms_norm(q,gain).view(2,2)
    k=torch.tensor([[3.,4.],[2.,-1.],[-1.,3.]],dtype=q.dtype,device=q.device)
    v=torch.tensor([[1.,2.],[2.,-1.],[.5,.25]],dtype=q.dtype,device=q.device)
    keys=rms_norm(k,torch.tensor([1.1,.7],dtype=q.dtype,device=q.device))
    scores=normalized @ keys.T / math.sqrt(2)
    weights=scores.softmax(-1)
    return dict(query=normalized,keys=keys,values=v,scores=scores,weights=weights,output=weights@v)


def losses(logits: torch.Tensor, labels: torch.Tensor, multiplier: float=.01):
    """CE and z each average over valid targets. This is an explicit lab convention."""
    if logits.ndim != 2 or labels.shape != logits.shape[:1]:
        raise ValueError('expected logits[N,V] and labels[N]')
    if multiplier < 0 or not math.isfinite(multiplier):
        raise ValueError('multiplier must be finite and nonnegative')
    valid=labels != -100
    if not valid.any():
        raise ValueError('at least one valid target required')
    chosen_logits=logits[valid]
    chosen_labels=labels[valid]
    log_probs=F.log_softmax(chosen_logits,dim=-1)
    ce=-log_probs.gather(1,chosen_labels[:,None]).mean()
    z=multiplier*torch.logsumexp(chosen_logits,dim=-1).square().mean()
    return ce,z


def two_layer(x: torch.Tensor, first: torch.Tensor, second: torch.Tensor) -> torch.Tensor:
    """Row-input convention; first[hidden,input], second[output,hidden], no biases."""
    return F.relu(x @ first.T) @ second.T


def parameter_average(models: list[tuple[torch.Tensor,torch.Tensor]], weights: list[float]):
    if not models or len(models)!=len(weights):
        raise ValueError('each model needs a mixing weight')
    if any(w<0 or not math.isfinite(w) for w in weights) or not math.isclose(sum(weights),1.,abs_tol=1e-12):
        raise ValueError('weights must be nonnegative and sum to one')
    for model in models:
        if len(model)!=2 or any(a.shape!=b.shape for a,b in zip(models[0],model)):
            raise ValueError('parameter shapes must match; this does not prove functional alignment')
    return tuple(sum(w*model[i] for w,model in zip(weights,models)) for i in range(2))


def training_cost(nodes: Mapping[str,dict], target: str) -> dict:
    """Count each training edge once in a lineage DAG, including common ancestors once."""
    visiting:set[str]=set()
    complete:set[str]=set()

    def visit(name):
        if name in visiting:raise ValueError('lineage contains a cycle')
        if name in complete:return
        if name not in nodes:raise ValueError(f'unknown parent {name}')
        visiting.add(name)
        row=nodes[name]
        amount=row['tokens']
        if not isinstance(amount,int) or isinstance(amount,bool) or amount<0:
            raise ValueError('token counts must be nonnegative integers')
        for parent in row['parents']:visit(parent)
        visiting.remove(name);complete.add(name)

    visit(target)
    return dict(tokens=sum(nodes[name]['tokens'] for name in complete),included_nodes=sorted(complete))


def resource_ledger(model: Mapping[str,int], batch:int, length:int, bytes_per_value:int=2):
    """Integer arithmetic for declared no-bias, untied OLMo2/3 dense configs."""
    if any(not isinstance(v,int) or isinstance(v,bool) or v<=0 for v in [batch,length,bytes_per_value]):
        raise ValueError('batch, length and element bytes must be positive integers')
    d,L,q,k,h,m,V=(model[key] for key in ['width','layers','q_heads','kv_heads','head_dim','ffn','vocab'])
    if q%k:raise ValueError('Q heads must be divisible by KV heads')
    projections=d*q*h+2*d*k*h+q*h*d
    norms=2*d+q*h+k*h
    parameters=2*V*d+L*(projections+3*d*m+norms)+d
    global_layers=model.get('global_layers',L)
    local_layers=L-global_layers
    if not 0<=global_layers<=L:raise ValueError('invalid layer counts')
    window=model.get('window',length)
    full_kv=batch*L*length*2*k*h*bytes_per_value
    compact_kv=batch*(global_layers*length+local_layers*min(length,window))*2*k*h*bytes_per_value
    return dict(parameters=parameters,weight_payload_bytes=parameters*bytes_per_value,
                full_length_kv_bytes=full_kv,conditional_compact_kv_bytes=compact_kv,
                defined_16byte_training_state_bytes=16*parameters,
                note='16-byte state convention: 2-byte weights + 2-byte gradients + 4-byte master + two4-byte moments. Excludes activations, temporary copies, communication and allocator overhead. Compact KV requires an implementation that actually trims local layers.')
