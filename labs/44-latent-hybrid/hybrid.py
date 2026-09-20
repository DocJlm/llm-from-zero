"""Local/global multi-layer causal attention with real compact cache retention."""
from dataclasses import dataclass
import math
import torch

from common import finite64,positive,rotate,chunk_sizes


def documents_checked(documents,length):
    if len(documents)!=length or any(type(x) is not int or x<0 for x in documents):
        raise ValueError('one nonnegative integer document id per position is required')
    visited=set()
    previous=None
    for doc in documents:
        if doc!=previous:
            if doc in visited:raise ValueError('documents must be contiguous, not interleaved')
            visited.add(doc)
        previous=doc


def document_positions(documents):
    positions=[]
    for i,doc in enumerate(documents):
        positions.append(0 if i==0 or documents[i-1]!=doc else positions[-1]+1)
    return positions


def allowed_mask(queries,keys,documents,window,isolate=True):
    if window is not None:positive(window,'window')
    q,k=torch.tensor(queries),torch.tensor(keys)
    result=k[None,:]<=q[:,None]
    if window is not None:result=result&(q[:,None]-k[None,:]<window)
    if isolate:
        labels=torch.tensor(documents)
        result=result&(labels[q][:,None]==labels[k][None,:])
    return result


def make_inputs(config,layers):
    positive(layers,'layers')
    if layers>len(config['layer_weight_factors']):raise ValueError('not enough fixed layer factors')
    x=torch.tensor(config['inputs'],dtype=torch.float64)[None]
    weights=[{name:torch.tensor(config[name],dtype=torch.float64)*factor for name in ('query','key','value','output')}
             for factor in config['layer_weight_factors'][:layers]]
    return x,weights


@dataclass(frozen=True)
class Cache:
    key:torch.Tensor
    value:torch.Tensor
    positions:tuple
    next_position:int


def layer(x,w,start,cache,documents,phase_positions,window,policy='compact',isolate=True):
    finite64(x)
    if x.ndim!=3:raise ValueError('input must be [B,T,D]')
    if policy not in ('full','compact'):raise ValueError('unknown cache policy')
    batch,time,width=x.shape
    if set(w)!={'query','key','value','output'}:raise ValueError('invalid projection names')
    kd,vd=w['key'].shape[0],w['value'].shape[0]
    for name,shape in [('query',(kd,width)),('key',(kd,width)),('value',(vd,width)),('output',(width,vd))]:finite64(w[name],shape)
    if type(start) is not int or start<0 or start+time>len(documents):raise ValueError('invalid chunk start/length')
    positions=tuple(range(start,start+time))
    q=rotate((x@w['query'].T)[:,None],phase_positions[start:start+time])
    k=rotate((x@w['key'].T)[:,None],phase_positions[start:start+time])
    v=(x@w['value'].T)[:,None]
    if cache is not None:
        if cache.next_position!=start:raise ValueError('cache append position mismatch')
        finite64(cache.key,(batch,1,len(cache.positions),kd))
        finite64(cache.value,(batch,1,len(cache.positions),vd))
        k=torch.cat((cache.key,k),2);v=torch.cat((cache.value,v),2)
        keys=cache.positions+positions
    else:keys=positions
    scores=q@k.transpose(-1,-2)/math.sqrt(kd)
    allowed=allowed_mask(positions,keys,documents,window,isolate)
    if not allowed.any(-1).all():raise ValueError('query has no visible real key')
    probabilities=scores.masked_fill(~allowed,-torch.inf).softmax(-1)
    out=x+(probabilities@v)[:,0]@w['output'].T
    # Compute every query in this chunk BEFORE discarding history.
    if policy=='compact' and window is not None:
        k=k[:,:,-window:,:].clone()
        v=v[:,:,-window:,:].clone()
        keys=keys[-window:]
    return out,Cache(k,v,keys,start+time),probabilities


def run(x,weights,pattern,window,documents,chunks,policy='compact',leak_global=False):
    finite64(x)
    if x.ndim!=3:raise ValueError('input must be [B,T,D]')
    if not pattern or any(t not in 'LG' for t in pattern) or len(pattern)!=len(weights):raise ValueError('invalid pattern')
    positive(window,'window')
    documents_checked(documents,x.shape[1])
    chunk_sizes(chunks,x.shape[1])
    phases=document_positions(documents)
    caches=[None]*len(pattern)
    output=[];start=0
    for size in chunks:
        hidden=x[:,start:start+size]
        for index,kind in enumerate(pattern):
            visible_window=window if kind=='L' else None
            isolate=not (leak_global and kind=='G')
            hidden,caches[index],_=layer(hidden,weights[index],start,caches[index],documents,phases,visible_window,policy,isolate)
        output.append(hidden);start+=size
    return torch.cat(output,1),caches


def reachable(pattern,length,window,documents,leak_global=False):
    """Independent Python set recurrence, not a call to the tensor mask helper."""
    documents_checked(documents,length)
    ancestors=[{t} for t in range(length)]
    layers=[]
    for kind in pattern:
        current=[]
        for t in range(length):
            visible=[]
            for j in range(t+1):
                same=(documents[j]==documents[t]) or (leak_global and kind=='G')
                if same and (kind=='G' or t-j<window):visible.append(j)
            result=set(ancestors[t])  # Residual is an explicit edge.
            for j in visible:result.update(ancestors[j])
            current.append(result)
        ancestors=current
        layers.append([sorted(a) for a in current])
    return layers


def input_jacobian(x,weights,pattern,window,documents,leak_global=False):
    z=x.detach().clone().requires_grad_(True)
    out=run(z,weights,pattern,window,documents,[x.shape[1]],'full',leak_global)[0]
    gradients=[]
    for t in range(x.shape[1]):
        gradients.append(torch.autograd.grad(out[0,t].sum(),z,retain_graph=True)[0][0])
    return torch.stack(gradients)


def footprint(caches):
    rows=[]
    for index,c in enumerate(caches):
        rows.append(dict(layer=index,positions=list(c.positions),slots=len(c.positions),
                         key_shape=list(c.key.shape),value_shape=list(c.value.shape),
                         logical_bytes=(c.key.numel()+c.value.numel())*c.key.element_size(),
                         storage_bytes=c.key.untyped_storage().nbytes()+c.value.untyped_storage().nbytes()))
    return dict(layers=rows,logical_bytes=sum(r['logical_bytes'] for r in rows),storage_bytes=sum(r['storage_bytes'] for r in rows),
                scope='These K/V tensor storages only, not allocator/process peak or retained backward graphs.')


def sink_attention(scores,values,sink):
    for x in (scores,values,sink):
        if not isinstance(x,torch.Tensor) or x.dtype!=torch.float64 or x.device.type!='cpu' or not torch.isfinite(x).all():
            raise ValueError('sink inputs must be finite CPU float64 tensors')
    if scores.ndim!=1 or values.ndim!=2 or values.shape[0]!=scores.numel() or values.shape[1]<1 or sink.ndim!=0:
        raise ValueError('expected scores[S],values[S,D],sink scalar')
    probabilities=torch.cat((scores,sink.reshape(1))).softmax(0)
    return probabilities[:-1]@values,probabilities


def shared_sources(total_layers=25,first_shared=20):
    positive(total_layers,'total_layers');positive(first_shared,'first_shared')
    if first_shared>total_layers or first_shared<5:raise ValueError('both layer types must precede sharing')
    types=['G' if (i+1)%5==0 else 'L' for i in range(total_layers)]
    indices=[]
    for i,kind in enumerate(types):
        if i<first_shared:indices.append(i)
        else:indices.append(max(j for j in range(first_shared) if types[j]==kind))
    return dict(types=types,sources=indices,distinct_sources=len(set(indices)),query_layers=total_layers,
                boundary='Source-index arithmetic inspired by the fixed Gemma3n rule; not a complete Gemma forward or memory measurement.')


def early_eviction_probe(config):
    """A known bad boundary, with the original coincident outputs preserved as evidence."""
    x, weights = make_inputs(config, 1)
    documents = [0] * x.shape[1]
    phases = list(range(x.shape[1]))
    rows = {}
    for name in ('original', 'one_value_changed'):
        z = x.clone()
        if name == 'one_value_changed':
            z[0, 1, 0] += .1
        _, cache, _ = layer(z[:, :3], weights[0], 0, None, documents, phases, 3)
        correct, _, _ = layer(z[:, 3:5], weights[0], 3, cache, documents, phases, 3)
        # Incorrectly keep only old position 2 before computing queries 3 and 4.
        bad = Cache(cache.key[:, :, -1:].clone(), cache.value[:, :, -1:].clone(), (2,), 3)
        wrong, _, _ = layer(z[:, 3:5], weights[0], 3, bad, documents, phases, 3)
        rows[name] = dict(inputs=z.tolist(), correct=correct.tolist(), wrong=wrong.tolist(),
                         maximum_error=(correct - wrong).abs().max().item(),
                         second_query_error=(correct[:, 1:] - wrong[:, 1:]).abs().max().item())
    return dict(probes=rows, correct_query3_keys=[1, 2, 3], wrong_query3_keys=[2, 3],
                reason='Original visible V vectors coincide. Add 0.1 only to input[0,1,0] to expose removal of key 1; this is a separate controlled fault probe, not a changed main comparison.')
