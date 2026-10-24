"""Original tiny conditional flow transformer. No upstream source or weights."""
from dataclasses import dataclass,asdict
import math
import torch
from torch import nn
import torch.nn.functional as F
from spec import VOCAB,MAX_TEXT
@dataclass(frozen=True)
class Config:
    size:int=64
    patch:int=8
    width:int=64
    heads:int=4
    layers:int=3
    ff:int=128
    text_length:int=MAX_TEXT
    vocab:int=len(VOCAB)
    def validate(self):
        if self.size%self.patch or self.width%self.heads or self.width//self.heads%4:raise ValueError('patch/head/paired-position dimensions')
        if min(self.layers,self.ff,self.text_length)<1:raise ValueError('positive model dimensions')
    @property
    def image_tokens(self):return (self.size//self.patch)**2
    @property
    def prefix_length(self):return self.text_length+self.image_tokens
def patchify(x,p=8):
    b,c,h,w=x.shape
    if c!=3 or h%p or w%p:raise ValueError('RGB image divisible by patch required')
    return x.reshape(b,c,h//p,p,w//p,p).permute(0,2,4,1,3,5).reshape(b,(h//p)*(w//p),c*p*p)
def unpatchify(x,size=64,p=8):
    b,n,d=x.shape;g=size//p
    if n!=g*g or d!=3*p*p:raise ValueError('image token shape')
    return x.reshape(b,g,g,3,p,p).permute(0,3,1,4,2,5).reshape(b,3,size,size)
def rope(x,coords):
    d=x.shape[-1]
    if d%4 or coords.shape!=(x.shape[-2],2):raise ValueError('paired 2D coordinates')
    freq=torch.exp(-math.log(10000)*torch.arange(d//4,device=x.device,dtype=x.dtype)/(d//4))
    angle=coords.to(x)[:,:,None]*freq[None,None,:]
    a=x.reshape(*x.shape[:-1],2,d//4,2);c=angle.cos()[None,None];s=angle.sin()[None,None]
    return torch.stack((a[...,0]*c-a[...,1]*s,a[...,0]*s+a[...,1]*c),dim=-1).reshape_as(x)
class RMS(nn.Module):
    def __init__(self,d):super().__init__();self.weight=nn.Parameter(torch.ones(d))
    def forward(self,x):return x*torch.rsqrt(x.square().mean(-1,keepdim=True)+1e-6)*self.weight
class Attention(nn.Module):
    def __init__(self,c):
        super().__init__();self.h=c.heads;self.d=c.width//c.heads
        self.qkv=nn.Linear(c.width,3*c.width,bias=False);self.out=nn.Linear(c.width,c.width,bias=False)
        self.q_norm=RMS(self.d);self.k_norm=RMS(self.d)
    def forward(self,x,coords,valid_keys,prefix=None):
        b,n,w=x.shape;q,k,v=self.qkv(x).reshape(b,n,3,self.h,self.d).permute(2,0,3,1,4).unbind(0)
        q=self.q_norm(rope(q,coords));k=self.k_norm(rope(k,coords));new_kv=(k,v)
        if prefix is not None:k=torch.cat((prefix[0],k),-2);v=torch.cat((prefix[1],v),-2)
        if valid_keys.shape!=(b,n,k.shape[-2]) or not valid_keys.any(-1).all():raise ValueError('nonempty attention rows required')
        scores=q@k.transpose(-1,-2)/math.sqrt(self.d)
        weights=scores.masked_fill(~valid_keys[:,None],-torch.inf).softmax(-1)
        y=(weights@v).transpose(1,2).reshape(b,n,w)
        return self.out(y),new_kv
class Block(nn.Module):
    def __init__(self,c):
        super().__init__();self.n1=nn.LayerNorm(c.width);self.attn=Attention(c);self.n2=nn.LayerNorm(c.width)
        self.fc1=nn.Linear(c.width,c.ff);self.fc2=nn.Linear(c.ff,c.width)
    def forward(self,x,coords,mask,prefix=None):
        a,kv=self.attn(self.n1(x),coords,mask,prefix);x=x+a
        return x+self.fc2(F.gelu(self.fc1(self.n2(x)))),kv
class Editor(nn.Module):
    def __init__(self,c=Config()):
        super().__init__();c.validate();self.config=c;self.calls={'full':0,'prefill':0,'cached':0}
        self.text=nn.Embedding(c.vocab,c.width,padding_idx=0);self.types=nn.Embedding(4,c.width)
        self.condition_proj=nn.Linear(3*c.patch*c.patch,c.width);self.noisy_proj=nn.Linear(3*c.patch*c.patch,c.width)
        self.null=nn.Parameter(torch.zeros(c.width));self.time1=nn.Linear(c.width,c.ff);self.time2=nn.Linear(c.ff,c.width)
        self.blocks=nn.ModuleList([Block(c) for _ in range(c.layers)]);self.norm=nn.LayerNorm(c.width);self.head=nn.Linear(c.width,3*c.patch*c.patch)
        g=c.size//c.patch;grid=torch.stack(torch.meshgrid(torch.arange(g),torch.arange(g),indexing='ij'),-1).reshape(-1,2)
        self.register_buffer('grid',grid,persistent=False)
    def _prefix(self,tokens,condition,arm):
        c=self.config
        if tokens.ndim!=2 or tokens.shape[1]!=c.text_length or tokens.dtype!=torch.long:raise ValueError('instruction shape/dtype')
        if (tokens<0).any() or (tokens>=c.vocab).any() or not (tokens!=0).any(1).all():raise ValueError('instruction vocabulary/empty')
        b=tokens.shape[0]
        if arm=='text':visual=self.null.expand(b,c.image_tokens,-1)
        elif arm in ['clean','noisy']:
            if condition is None or condition.shape!=(b,3,c.size,c.size) or not torch.isfinite(condition).all():raise ValueError('condition image')
            visual=self.condition_proj(patchify(condition,c.patch))
        else:raise ValueError('arm')
        out=torch.cat((self.text(tokens)+self.types.weight[0],visual+self.types.weight[1]),1)
        valid=torch.cat((tokens!=0,torch.ones(b,c.image_tokens,dtype=torch.bool,device=tokens.device)),1)
        pos=torch.arange(c.text_length,device=tokens.device);coords=torch.cat((torch.stack((pos,pos),1),self.grid),0)
        return out,valid,coords
    def _dynamic(self,x,t):
        c=self.config
        if x.ndim!=4 or x.shape[1:]!=(3,c.size,c.size) or not torch.isfinite(x).all():raise ValueError('current image')
        if t.shape!=(x.shape[0],) or not torch.isfinite(t).all() or (t<0).any() or (t>1).any():raise ValueError('time in [0,1]')
        freq=torch.exp(-math.log(10000)*torch.arange(c.width//2,device=x.device,dtype=x.dtype)/(c.width//2))
        phase=t[:,None]*1000*freq[None,:];emb=torch.cat((phase.cos(),phase.sin()),-1)
        time=self.time2(F.silu(self.time1(emb)))[:,None]+self.types.weight[2]
        out=torch.cat((time,self.noisy_proj(patchify(x,c.patch))+self.types.weight[3]),1)
        return out,torch.cat((self.grid.new_zeros(1,2),self.grid),0)
    def _output(self,x):return unpatchify(self.head(self.norm(x[:,1:])),self.config.size,self.config.patch)
    def forward(self,x,t,tokens,condition=None,arm='clean',return_prefix=False):
        p,valid,pc=self._prefix(tokens,condition,arm);d,dc=self._dynamic(x,t);b,pl,_=p.shape;dl=d.shape[1]
        mask=torch.cat((valid,torch.ones(b,dl,dtype=torch.bool,device=x.device)),1)[:,None,:].expand(b,pl+dl,pl+dl).clone();mask[:,:pl,pl:]=False
        z=torch.cat((p,d),1);coords=torch.cat((pc,dc));trace=[]
        for layer in self.blocks:
            z,kv=layer(z,coords,mask);trace.append((kv[0][:,:,:pl],kv[1][:,:,:pl],z[:,:pl]))
        self.calls['full']+=1;out=self._output(z[:,pl:])
        return (out,trace) if return_prefix else out
    def prefill(self,tokens,condition=None,arm='clean'):
        if torch.is_grad_enabled():raise ValueError('inference cache requires no_grad')
        if arm=='noisy':raise ValueError('time-changing condition cannot reuse prefix')
        p,valid,coords=self._prefix(tokens,condition,arm);b,n,_=p.shape;mask=valid[:,None,:].expand(b,n,n);cache=[]
        for layer in self.blocks:p,kv=layer(p,coords,mask);cache.append(tuple(v.detach().clone() for v in kv))
        self.calls['prefill']+=1
        return {'schema':1,'owner':id(self),'versions':tuple(p._version for p in self.parameters()),'config':asdict(self.config),'arm':arm,'valid':valid.clone(),'layers':cache}
    def forward_cached(self,x,t,cache):
        if torch.is_grad_enabled():raise ValueError('inference cache requires no_grad')
        if cache.get('schema')!=1 or cache.get('owner')!=id(self) or cache.get('versions')!=tuple(p._version for p in self.parameters()) or cache.get('config')!=asdict(self.config) or cache.get('arm') not in ['clean','text']:raise ValueError('cache identity/config/parameters')
        d,coords=self._dynamic(x,t);b,n,_=d.shape;c=self.config;valid=cache['valid']
        if valid.shape!=(b,c.prefix_length) or valid.dtype!=torch.bool or len(cache['layers'])!=c.layers:raise ValueError('cache mask/layers')
        mask=torch.cat((valid,torch.ones(b,n,dtype=torch.bool,device=x.device)),1)[:,None,:].expand(b,n,c.prefix_length+n)
        for layer,kv in zip(self.blocks,cache['layers']):
            if len(kv)!=2 or any(v.shape!=(b,c.heads,c.prefix_length,c.width//c.heads) or not torch.isfinite(v).all() for v in kv):raise ValueError('cache tensor')
            d,_=layer(d,coords,mask,kv)
        self.calls['cached']+=1;return self._output(d)
def condition_at(source,t,eta,arm):
    if arm=='text':return None
    if arm=='clean':return source
    if arm!='noisy':raise ValueError('arm')
    if eta.shape!=source.shape:raise ValueError('condition noise')
    tt=t[:,None,None,None];return (1-tt)*source+tt*eta
def flow_target(target,noise,t):
    if noise.shape!=target.shape or t.shape!=(target.shape[0],):raise ValueError('flow shapes')
    tt=t[:,None,None,None];return (1-tt)*target+tt*noise,noise-target
def loss_parts(pred,target,source,image_target):
    if pred.shape!=target.shape or source.shape!=pred.shape or image_target.shape!=pred.shape:raise ValueError('loss shapes')
    ink=((source<1).any(1,keepdim=True)|(image_target<1).any(1,keepdim=True)).to(pred.dtype)
    weight=1+3*ink
    return ((pred-target).square()*weight).sum(),weight.sum()*3
def time_grid(steps,shift=1.0):
    if not isinstance(steps,int) or steps<1 or not math.isfinite(shift) or shift<=0:raise ValueError('positive steps/shift')
    t=torch.linspace(1,0,steps+1);return shift*t/(1+(shift-1)*t)
