"""Original optional PyTorch core; deliberately not a full SFT/RL trainer."""
import math
import torch
from torch import nn
from task_data import VOCAB
class RMSNorm(nn.Module):
    def __init__(self,width):super().__init__();self.weight=nn.Parameter(torch.ones(width))
    def forward(self,x):return x*torch.rsqrt(x.square().mean(-1,keepdim=True)+1e-5)*self.weight
class Block(nn.Module):
    def __init__(self,width=128,heads=4,ffn=512):
        super().__init__();self.heads=heads;self.dim=width//heads
        self.norm1=RMSNorm(width);self.norm2=RMSNorm(width)
        self.q=nn.Linear(width,width,bias=False);self.k=nn.Linear(width,width,bias=False);self.v=nn.Linear(width,width,bias=False);self.o=nn.Linear(width,width,bias=False)
        self.up=nn.Linear(width,ffn,bias=False);self.down=nn.Linear(ffn,width,bias=False)
        self.register_buffer('inv_freq',1/(10000**(torch.arange(0,self.dim,2).float()/self.dim)),persistent=False)
    def rope(self,x):
        angle=torch.arange(x.shape[2],device=x.device,dtype=x.dtype)[:,None]*self.inv_freq.to(x.dtype)[None,:]
        cos=angle.cos()[None,None];sin=angle.sin()[None,None];a,b=x[...,0::2],x[...,1::2]
        return torch.stack((a*cos-b*sin,a*sin+b*cos),dim=-1).flatten(-2)
    def forward(self,x,valid):
        batch,n,width=x.shape;y=self.norm1(x)
        q,k,v=[layer(y).reshape(batch,n,self.heads,self.dim).transpose(1,2) for layer in [self.q,self.k,self.v]]
        q,k=self.rope(q),self.rope(k);scores=(q@k.transpose(-1,-2))/math.sqrt(self.dim)
        allowed=torch.ones(n,n,device=x.device,dtype=torch.bool).tril()[None,None]&valid[:,None,None,:]
        weights=scores.masked_fill(~allowed,float('-inf')).softmax(-1)
        x=x+self.o((weights@v).transpose(1,2).reshape(batch,n,width))
        return x+self.down(torch.relu(self.up(self.norm2(x))))
class TinyDecoder(nn.Module):
    def __init__(self):
        super().__init__();self.embed=nn.Embedding(len(VOCAB),128);self.blocks=nn.ModuleList([Block(),Block()]);self.norm=RMSNorm(128);self.head=nn.Linear(128,len(VOCAB),bias=False)
    def forward(self,ids,lengths):
        if ids.ndim!=2 or ids.dtype!=torch.long or lengths.shape!=(ids.shape[0],):raise ValueError('invalid IDs/lengths shape')
        if lengths.dtype!=torch.long or torch.any(lengths<1) or torch.any(lengths>ids.shape[1]):raise ValueError('invalid lengths')
        if torch.any(ids<0) or torch.any(ids>=len(VOCAB)):raise ValueError('token ID outside vocabulary')
        valid=torch.arange(ids.shape[1],device=ids.device)[None,:]<lengths[:,None];x=self.embed(ids)
        for block in self.blocks:x=block(x,valid)
        return self.head(self.norm(x))
def pack_sequences(prompts,responses,extra_padding=0):
    if len(prompts)!=len(responses) or not prompts or type(extra_padding) is not int or extra_padding<0:raise ValueError('invalid batch')
    full=[];lengths=[]
    for p,r in zip(prompts,responses):
        if not p or not r or any(type(x) is not int or not 0<=x<len(VOCAB) for x in p+r):raise ValueError('invalid sequence')
        full.append(p+r);lengths.append(len(p+r))
    n=max(lengths)+extra_padding;ids=torch.zeros(len(full),n,dtype=torch.long);mask=torch.zeros(len(full),n-1,dtype=torch.bool)
    for i,(row,p) in enumerate(zip(full,prompts)):
        ids[i,:len(row)]=torch.tensor(row);mask[i,len(p)-1:len(row)-1]=True
    return ids[:,:-1],ids[:,1:],torch.tensor([n-1 for n in lengths]),mask
def selected_logprobs(logits,targets):
    if logits.shape[:2]!=targets.shape:raise ValueError('target shape mismatch')
    return logits.log_softmax(-1).gather(-1,targets[...,None]).squeeze(-1)
def group_objective(new,old,advantages,mask,group_ids,*,method,normalization,group_size=8):
    """Positive objective to maximize; callers minimize its negative."""
    if method not in ['ppo','cispo'] or normalization not in ['sample','token']:raise ValueError('unknown method/normalization')
    if new.ndim!=2 or old.shape!=new.shape or mask.shape!=new.shape or mask.dtype!=torch.bool:raise ValueError('invalid logprob/mask shapes')
    b=new.shape[0]
    if advantages.shape!=(b,) or group_ids.shape!=(b,) or group_ids.dtype!=torch.long:raise ValueError('invalid group metadata')
    if old.requires_grad or advantages.requires_grad:raise ValueError('old probabilities and advantages must be frozen')
    if type(group_size) is not int or group_size<2 or b==0 or torch.any(mask.sum(1)==0):raise ValueError('empty or undersized group/response')
    if not torch.isfinite(new[mask]).all() or not torch.isfinite(old[mask]).all() or not torch.isfinite(advantages).all():raise ValueError('nonfinite valid log probability/advantage')
    safe_new=torch.where(mask,new,torch.zeros_like(new));safe_old=torch.where(mask,old,torch.zeros_like(old));ratio=(safe_new-safe_old).exp()
    if not torch.isfinite(ratio).all():raise ValueError('importance ratio overflow')
    a=advantages[:,None]
    term=ratio.clamp(max=1.2).detach()*a*safe_new if method=='cispo' else torch.minimum(ratio*a,ratio.clamp(.8,1.2)*a)
    term=torch.where(mask,term,torch.zeros_like(term));parts=[]
    for g in torch.unique(group_ids):
        rows=group_ids==g
        if int(rows.sum())!=group_size:raise ValueError('incomplete question group')
        part=(term[rows].sum(1)/mask[rows].sum(1)).mean() if normalization=='sample' else term[rows].sum()/mask[rows].sum()
        parts.append(part)
    return torch.stack(parts).mean()
