"""Original small decoder: expanded queries, grouped KV, RoPE and explicit causal masks."""
import math
import torch
from torch import nn
from torch.nn import functional as F
from counter_io import TOKENS

DEFAULT_ARCH={'vocab_size':38,'hidden_size':32,'layers':2,'query_heads':8,'kv_heads':2,'head_dim':8,
              'intermediate_size':64,'max_context':512,'rope_theta':10000.0,'residual_dropout':0.1,'rms_eps':1e-6}

def validate_arch(c):
    if not isinstance(c,dict) or set(c)!=set(DEFAULT_ARCH):raise ValueError('architecture keys')
    for key in ['vocab_size','hidden_size','layers','query_heads','kv_heads','head_dim','intermediate_size','max_context']:
        if type(c[key]) is not int or c[key]<1:raise ValueError('architecture '+key)
    if c['vocab_size']!=len(TOKENS) or c['head_dim']%2 or c['query_heads']%c['kv_heads']:raise ValueError('vocabulary/GQA/RoPE dimensions')
    for key in ['rope_theta','residual_dropout','rms_eps']:
        if type(c[key]) not in (int,float) or not math.isfinite(c[key]):raise ValueError(key)
    if c['rope_theta']<=1 or not 0<=c['residual_dropout']<1 or c['rms_eps']<=0:raise ValueError('architecture bounds')
    return c

class RMSNorm(nn.Module):
    def __init__(self,width,eps):
        super().__init__();self.weight=nn.Parameter(torch.ones(width));self.eps=eps
    def forward(self,x):
        return x*torch.rsqrt(x.square().mean(dim=-1,keepdim=True)+self.eps)*self.weight

class Attention(nn.Module):
    def __init__(self,c):
        super().__init__();self.c=c;h=c['hidden_size'];q=c['query_heads']*c['head_dim'];k=c['kv_heads']*c['head_dim']
        self.q=nn.Linear(h,q,bias=True);self.k=nn.Linear(h,k,bias=True);self.v=nn.Linear(h,k,bias=True);self.o=nn.Linear(q,h,bias=False)
        self.register_buffer('inv_frequency',c['rope_theta']**(-torch.arange(0,c['head_dim'],2,dtype=torch.float32)/c['head_dim']),persistent=False)
    def rotate(self,x,positions):
        phase=positions.float()[:,None]*self.inv_frequency[None,:];phase=torch.cat([phase,phase],dim=-1)[None,None,:,:]
        half=x.shape[-1]//2;turned=torch.cat([-x[...,half:],x[...,:half]],dim=-1)
        return x*phase.cos()+turned*phase.sin()
    def forward(self,x,key_mask,past=None):
        b,t,_=x.shape;c=self.c;old=0 if past is None else past[0].shape[2]
        positions=torch.arange(old,old+t,device=x.device)
        q=self.rotate(self.q(x).view(b,t,c['query_heads'],c['head_dim']).transpose(1,2),positions)
        k=self.rotate(self.k(x).view(b,t,c['kv_heads'],c['head_dim']).transpose(1,2),positions)
        v=self.v(x).view(b,t,c['kv_heads'],c['head_dim']).transpose(1,2)
        if past is not None:k=torch.cat([past[0],k],dim=2);v=torch.cat([past[1],v],dim=2)
        repeated_k=k.repeat_interleave(c['query_heads']//c['kv_heads'],dim=1)
        repeated_v=v.repeat_interleave(c['query_heads']//c['kv_heads'],dim=1)
        scores=(q@repeated_k.transpose(-1,-2))/math.sqrt(c['head_dim'])
        allowed=(torch.arange(old+t,device=x.device)[None,:]<=positions[:,None])[None,None,:,:]&key_mask[:,None,None,:]
        probabilities=F.softmax(scores.masked_fill(~allowed,float('-inf')),dim=-1)
        attended=(probabilities@repeated_v).transpose(1,2).contiguous().reshape(b,t,-1)
        return self.o(attended),(k,v)

class Block(nn.Module):
    def __init__(self,c):
        super().__init__();h=c['hidden_size'];m=c['intermediate_size'];self.c=c
        self.norm1=RMSNorm(h,c['rms_eps']);self.norm2=RMSNorm(h,c['rms_eps']);self.attention=Attention(c)
        self.gate=nn.Linear(h,m,bias=False);self.up=nn.Linear(h,m,bias=False);self.down=nn.Linear(m,h,bias=False)
    def forward(self,x,key_mask,past=None):
        y,cache=self.attention(self.norm1(x),key_mask,past)
        x=x+F.dropout(y,p=self.c['residual_dropout'],training=self.training)
        z=self.norm2(x);y=self.down(F.silu(self.gate(z))*self.up(z))
        return x+F.dropout(y,p=self.c['residual_dropout'],training=self.training),cache

class CounterDecoder(nn.Module):
    def __init__(self,arch=None):
        super().__init__();self.arch=dict(DEFAULT_ARCH if arch is None else validate_arch(arch));c=self.arch
        self.embedding=nn.Embedding(c['vocab_size'],c['hidden_size'],padding_idx=0)
        self.blocks=nn.ModuleList([Block(c) for _ in range(c['layers'])]);self.norm=RMSNorm(c['hidden_size'],c['rms_eps'])
        self.output=nn.Linear(c['hidden_size'],c['vocab_size'],bias=False)
        self.work={'forward_calls':0,'input_token_positions':0}
        for module in self.modules():
            if isinstance(module,(nn.Linear,nn.Embedding)):
                nn.init.normal_(module.weight,mean=0,std=.02)
                if getattr(module,'bias',None) is not None:nn.init.zeros_(module.bias)
        with torch.no_grad():self.embedding.weight[0].zero_()
    def forward(self,ids,key_mask=None,past=None,use_cache=False):
        c=self.arch
        if ids.ndim!=2 or ids.dtype!=torch.long or ids.shape[0]<1 or ids.shape[1]<1:raise ValueError('token tensor shape/type')
        if int(ids.min())<0 or int(ids.max())>=c['vocab_size']:raise ValueError('token range')
        b,t=ids.shape;old=0
        if past is not None:
            if len(past)!=c['layers']:raise ValueError('cache layers')
            old=past[0][0].shape[2]
            for pair in past:
                if len(pair)!=2 or any(tuple(v.shape)!=(b,c['kv_heads'],old,c['head_dim']) for v in pair):raise ValueError('cache shape')
        if old+t>c['max_context']:raise ValueError('context limit')
        if key_mask is None:key_mask=torch.ones((b,old+t),dtype=torch.bool,device=ids.device)
        if key_mask.dtype!=torch.bool or tuple(key_mask.shape)!=(b,old+t) or not bool(key_mask[:,0].all()):raise ValueError('attention key mask')
        self.work['forward_calls']+=1;self.work['input_token_positions']+=ids.numel()
        x=self.embedding(ids);new=[]
        for i,block in enumerate(self.blocks):
            x,kv=block(x,key_mask,None if past is None else past[i]);new.append(kv)
        return self.output(self.norm(x)),new if use_cache else None

def token_loss_sum(logits,labels):
    if logits.shape[:-1]!=labels.shape or labels.dtype!=torch.long:raise ValueError('loss shapes')
    return F.cross_entropy(logits.reshape(-1,logits.shape[-1]),labels.reshape(-1),ignore_index=-100,reduction='sum')
