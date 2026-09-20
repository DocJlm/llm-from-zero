"""Three equivalent MLA computations plus cached chunks; all parameter paths differentiable."""
from dataclasses import dataclass
import math
import torch

from common import positive,finite64,rotate,norm,chunk_sizes


@dataclass(frozen=True)
class Dimensions:
    width:int=6
    heads:int=2
    latent:int=3
    content:int=2
    rotary:int=2
    value:int=2
    epsilon:float=1e-6

    def __post_init__(self):
        for key in ('width','heads','latent','content','rotary','value'):positive(getattr(self,key),key)
        if self.rotary%2:raise ValueError('rotary must be even')
        if not math.isfinite(self.epsilon) or self.epsilon<=0:raise ValueError('invalid epsilon')


def make_inputs(config,seed):
    d=Dimensions(**{k:config[k] for k in Dimensions.__dataclass_fields__})
    positive(config['batch'],'batch');positive(config['length'],'length')
    generator=torch.Generator().manual_seed(seed)
    def random(*shape):return torch.randn(*shape,generator=generator,dtype=torch.float64)*.3
    x=random(config['batch'],config['length'],d.width)
    w=dict(down=random(d.latent,d.width),gain=torch.tensor(config['gain'],dtype=torch.float64),
           key_up=random(d.heads,d.content,d.latent),value_up=random(d.heads,d.value,d.latent),
           query_content=random(d.heads*d.content,d.width),query_rotary=random(d.heads*d.rotary,d.width),
           key_rotary=random(d.rotary,d.width),output=random(d.width,d.heads*d.value))
    return x,w,d


def validate(x,w,d):
    finite64(x)
    if x.ndim!=3 or x.shape[-1]!=d.width:raise ValueError('MLA input must be [B,T,width]')
    expected=dict(down=(d.latent,d.width),gain=(d.latent,),key_up=(d.heads,d.content,d.latent),
                  value_up=(d.heads,d.value,d.latent),query_content=(d.heads*d.content,d.width),
                  query_rotary=(d.heads*d.rotary,d.width),key_rotary=(d.rotary,d.width),output=(d.width,d.heads*d.value))
    if set(w)!=set(expected):raise ValueError('incorrect MLA weight names')
    for key,shape in expected.items():finite64(w[key],shape)


@dataclass(frozen=True)
class Cache:
    latent:torch.Tensor
    rotary:torch.Tensor
    positions:tuple
    dimensions:Dimensions


def forward(x,w,d,mode='absorbed',start=0,cache=None):
    validate(x,w,d)
    if mode not in ('expanded','absorbed','output_absorbed'):raise ValueError('unknown MLA mode')
    if type(start) is not int or start<0:raise ValueError('invalid start')
    batch,time,_=x.shape
    positions=tuple(range(start,start+time))
    c=norm(x@w['down'].T,w['gain'],d.epsilon)
    qc=(x@w['query_content'].T).reshape(batch,time,d.heads,d.content).transpose(1,2)
    qr=(x@w['query_rotary'].T).reshape(batch,time,d.heads,d.rotary).transpose(1,2)
    qr=rotate(qr,positions)
    kr=rotate((x@w['key_rotary'].T)[:,None],positions)[:,0]
    if cache is not None:
        if cache.dimensions!=d:raise ValueError('cache dimensions or norm setting changed')
        if not cache.positions or cache.positions[-1]+1!=start:raise ValueError('cache position discontinuity')
        finite64(cache.latent,(batch,len(cache.positions),d.latent))
        finite64(cache.rotary,(batch,len(cache.positions),d.rotary))
        c=torch.cat((cache.latent,c),dim=1)
        kr=torch.cat((cache.rotary,kr),dim=1)
        all_positions=cache.positions+positions
    else:all_positions=positions
    positional_scores=torch.einsum('bhtr,bsr->bhts',qr,kr)
    if mode=='expanded':
        keys=torch.einsum('bsr,hkr->bhsk',c,w['key_up'])
        values=torch.einsum('bsr,hvr->bhsv',c,w['value_up'])
        content_scores=qc@keys.transpose(-1,-2)
    else:
        latent_query=torch.einsum('bhtk,hkr->bhtr',qc,w['key_up'])
        content_scores=torch.einsum('bhtr,bsr->bhts',latent_query,c)
    scores=(content_scores+positional_scores)/math.sqrt(d.content+d.rotary)
    allowed=torch.tensor(all_positions)[None,:]<=torch.tensor(positions)[:,None]
    probabilities=scores.masked_fill(~allowed,-torch.inf).softmax(-1)
    if mode=='expanded':heads=probabilities@values
    else:
        mixed=torch.einsum('bhts,bsr->bhtr',probabilities,c)
        if mode=='output_absorbed':
            # Keep this graph: these products depend on both original parameter tensors.
            matrices=torch.stack([w['output'][:,h*d.value:(h+1)*d.value]@w['value_up'][h] for h in range(d.heads)])
            result=torch.einsum('bhtr,hdr->btd',mixed,matrices)
            return result,Cache(c,kr,all_positions,d),probabilities
        heads=torch.einsum('bhtr,hvr->bhtv',mixed,w['value_up'])
    result=heads.transpose(1,2).reshape(batch,time,d.heads*d.value)@w['output'].T
    return result,Cache(c,kr,all_positions,d),probabilities


def cached(x,w,d,chunks,mode='absorbed'):
    chunk_sizes(chunks,x.shape[1])
    start,cache,outputs=0,None,[]
    for length in chunks:
        out,cache,_=forward(x[:,start:start+length],w,d,mode,start,cache)
        outputs.append(out);start+=length
    return torch.cat(outputs,dim=1),cache


def cache_budget(d,batch,length,element_bytes=8):
    for name,v in [('batch',batch),('length',length),('element_bytes',element_bytes)]:positive(v,name)
    per=dict(expanded_repeated_position=d.heads*(d.content+d.rotary+d.value),
             expanded_shared_position=d.heads*(d.content+d.value)+d.rotary,
             latent_shared_position=d.latent+d.rotary)
    return dict(per_token_elements=per,bytes={k:batch*length*v*element_bytes for k,v in per.items()},
                batch=batch,length=length,element_bytes=element_bytes,
                full_square_core_flops=dict(expanded=2*batch*d.heads*length**2*(d.content+d.rotary+d.value),
                                            absorbed=2*batch*d.heads*length**2*(2*d.latent+d.rotary)),
                core_scope='QK and weighted V/latent only; projections, norm, RoPE, softmax, backward and workspace excluded')


def norm_counterexample():
    gain=torch.ones(2,dtype=torch.float64)
    u=torch.diag(torch.tensor([2.,1.],dtype=torch.float64))
    a=torch.tensor([3.,4.],dtype=torch.float64,requires_grad=True)
    b=a.detach().clone().requires_grad_(True)
    first=u@norm(a,gain)
    second=norm(u@b,gain)
    first.sum().backward();second.sum().backward()
    return dict(input=[3.,4.],projection=u.tolist(),epsilon=1e-6,
                projection_after_norm=first.tolist(),norm_after_projection=second.tolist(),
                gradients=[a.grad.tolist(),b.grad.tolist()])
