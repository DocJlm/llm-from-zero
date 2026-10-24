"""Original tiny pixel-to-byte model, explicit attention and paired four-axis RoPE."""
from dataclasses import dataclass,asdict
import math
import torch
from torch import nn
import torch.nn.functional as F
from codec import VOCAB,IMAGE,features
from common import require

@dataclass(frozen=True)
class Config:
    merge:int=2
    spatial:bool=True
    max_length:int=512
    def validate(self):
        require(type(self.merge) is int and self.merge in [1,2],'merge')
        require(type(self.spatial) is bool,'spatial flag')
        require(type(self.max_length) is int and self.max_length in [512,1024],'context budget')
        require(self.merge==2 or self.max_length==1024,'merge1 requires 1024 context')

class RMS(nn.Module):
    def __init__(self,n,eps=1e-6):super().__init__();self.weight=nn.Parameter(torch.ones(n));self.eps=eps
    def forward(self,x):return x*torch.rsqrt(x.square().mean(-1,keepdim=True)+self.eps)*self.weight

def attend(q,k,v,allowed):
    # q heads may exceed kv heads. Explicit repeat is intentional for teaching.
    require(q.shape[1]%k.shape[1]==0,'GQA groups')
    if q.shape[1]!=k.shape[1]:k=k.repeat_interleave(q.shape[1]//k.shape[1],1);v=v.repeat_interleave(q.shape[1]//v.shape[1],1)
    scores=q@k.transpose(-1,-2)/math.sqrt(q.shape[-1]);mask=allowed[:,None]
    weights=torch.softmax(scores.masked_fill(~mask,torch.finfo(scores.dtype).min),-1)*mask
    weights=weights/weights.sum(-1,keepdim=True).clamp_min(torch.finfo(scores.dtype).tiny)
    return weights@v

def rope(x,positions):
    require(x.shape[-1]==16 and positions.shape==(*x.shape[:1],x.shape[2],4),'RoPE dimensions')
    inv=10000.**(-torch.arange(8,device=x.device,dtype=x.dtype)/8)
    theta=positions.to(x.dtype).repeat_interleave(2,-1)*inv
    c=theta.cos()[:,None];s=theta.sin()[:,None];a,b=x[...,:8],x[...,8:]
    return torch.cat([a*c-b*s,b*c+a*s],-1)

def positions_for(ids,merge,offset=0,spatial=True):
    batch,n=ids.shape;seq=torch.arange(offset,offset+n,device=ids.device).expand(batch,-1)
    pos=seq[...,None].repeat(1,1,4).clone()
    if spatial:
        slots=seq-3;h=12//merge;w=40//merge;count=features(merge);is_image=ids.eq(IMAGE)
        require(not bool((is_image&((slots<0)|(slots>=count))).any()),'image slot outside prefix')
        grid=(slots-1).clamp_min(0);x=grid%(w+1);y=grid//(w+1)
        x=torch.where(slots==0,torch.zeros_like(x),x);y=torch.where(slots==0,torch.zeros_like(y),y)
        x=torch.where(slots==count-1,torch.full_like(x,w),x);y=torch.where(slots==count-1,torch.full_like(y,h),y)
        pos[...,1]=torch.where(is_image,x,seq);pos[...,2]=torch.where(is_image,y,seq);pos[...,3]=torch.where(is_image,torch.zeros_like(seq),seq)
    return pos

class VisionBlock(nn.Module):
    def __init__(self):
        super().__init__();self.norm1=RMS(32);self.qkv=nn.Linear(32,96,bias=False);self.out=nn.Linear(32,32,bias=False);self.norm2=RMS(32);self.up=nn.Linear(32,64);self.down=nn.Linear(64,32)
    def forward(self,x):
        b,n,_=x.shape;q,k,v=self.qkv(self.norm1(x)).reshape(b,n,3,4,8).permute(2,0,3,1,4).unbind(0)
        mask=torch.ones(b,n,n,dtype=torch.bool,device=x.device)
        x=x+self.out(attend(q,k,v,mask).transpose(1,2).reshape(b,n,32))
        return x+self.down(F.gelu(self.up(self.norm2(x))))

class Vision(nn.Module):
    def __init__(self,merge):
        super().__init__();self.merge=merge;self.patch=nn.Linear(16,32);self.row=nn.Parameter(torch.empty(12,32));self.col=nn.Parameter(torch.empty(40,32));self.blocks=nn.ModuleList([VisionBlock() for _ in range(2)])
        self.pre=RMS(32);self.conv=nn.Conv2d(32,64,kernel_size=merge,stride=merge);self.point=nn.Conv2d(64,128,1);self.project=nn.Linear(128,64);self.post=RMS(64)
        self.line=nn.Parameter(torch.empty(64));self.begin=nn.Parameter(torch.empty(64));self.end=nn.Parameter(torch.empty(64))
        for p in [self.row,self.col,self.line,self.begin,self.end]:nn.init.normal_(p,std=.02)
    def forward(self,pixels):
        require(pixels.ndim==4 and pixels.shape[1:]==(1,48,160) and pixels.is_floating_point(),'pixels B1x48x160')
        require(bool(torch.isfinite(pixels).all()) and bool(((pixels>=0)&(pixels<=1)).all()),'pixels in [0,1]')
        b=pixels.shape[0]
        patches=pixels.unfold(2,4,4).unfold(3,4,4).permute(0,2,3,1,4,5).reshape(b,12,40,16)
        x=self.patch(patches)+self.row[None,:,None]+self.col[None,None,:];x=x.reshape(b,480,32)
        for block in self.blocks:x=block(x)
        x=self.pre(x).reshape(b,12,40,32).permute(0,3,1,2);x=self.point(F.gelu(self.conv(x))).permute(0,2,3,1)
        x=self.post(self.project(x));h,w=x.shape[1:3]
        rows=torch.cat([x,self.line.view(1,1,1,64).expand(b,h,1,64)],2).reshape(b,h*(w+1),64)
        return torch.cat([self.begin.view(1,1,64).expand(b,1,64),rows,self.end.view(1,1,64).expand(b,1,64)],1)

class Attention(nn.Module):
    def __init__(self,qk_norm=False):
        super().__init__();self.q=nn.Linear(64,64,bias=False);self.k=nn.Linear(64,32,bias=False);self.v=nn.Linear(64,32,bias=False);self.o=nn.Linear(64,64,bias=False)
        self.qnorm=RMS(16) if qk_norm else nn.Identity();self.knorm=RMS(16) if qk_norm else nn.Identity()
    def project(self,x,pos):
        b,n,_=x.shape;q=self.q(x).view(b,n,4,16).transpose(1,2);k=self.k(x).view(b,n,2,16).transpose(1,2);v=self.v(x).view(b,n,2,16).transpose(1,2)
        return rope(self.qnorm(q),pos),rope(self.knorm(k),pos),v
    def forward(self,x,pos,allowed,cache=None):
        q,k,v=self.project(x,pos)
        if cache is not None:k=torch.cat([cache[0],k],2);v=torch.cat([cache[1],v],2)
        y=attend(q,k,v,allowed).transpose(1,2).reshape_as(x)
        return self.o(y),(k,v)
    def draft(self,x,context,pos,context_pos,allowed):
        q,k,v=self.project(x,pos);_,ck,cv=self.project(context,context_pos)
        y=attend(q,torch.cat([ck,k],2),torch.cat([cv,v],2),allowed).transpose(1,2).reshape_as(x)
        return self.o(y)

class Block(nn.Module):
    def __init__(self,qk_norm=False):
        super().__init__();self.norm1=RMS(64);self.attn=Attention(qk_norm);self.norm2=RMS(64);self.gate=nn.Linear(64,128,bias=False);self.up=nn.Linear(64,128,bias=False);self.down=nn.Linear(128,64,bias=False)
    def ff(self,x):z=self.norm2(x);return self.down(F.silu(self.gate(z))*self.up(z))
    def forward(self,x,pos,allowed,cache=None):
        delta,kv=self.attn(self.norm1(x),pos,allowed,cache);x=x+delta;return x+self.ff(x),kv
    def draft(self,x,context,pos,context_pos,allowed):
        x=x+self.attn.draft(self.norm1(x),self.norm1(context),pos,context_pos,allowed);return x+self.ff(x)

class Model(nn.Module):
    def __init__(self,config=Config()):
        super().__init__();config.validate();self.config=config;self.vision=Vision(config.merge);self.embedding=nn.Embedding(VOCAB,64);self.blocks=nn.ModuleList([Block() for _ in range(4)]);self.norm=RMS(64)
        nn.init.normal_(self.embedding.weight,std=.02)
    def forward(self,ids,valid=None,pixels=None,image_features=None,cache=None):
        require(ids.ndim==2 and ids.dtype==torch.long and bool(((ids>=0)&(ids<VOCAB)).all()),'token IDs')
        if valid is None:valid=torch.ones_like(ids,dtype=torch.bool)
        require(valid.shape==ids.shape and valid.dtype==torch.bool,'valid mask')
        b,n=ids.shape;past=0 if cache is None else cache['valid'].shape[1]
        require(past+n<=self.config.max_length,'context overflow')
        require(not(pixels is not None and image_features is not None),'pixels or features, not both')
        if pixels is not None:image_features=self.vision(pixels)
        x=self.embedding(ids);mask=ids.eq(IMAGE)&valid
        if bool(mask.any()):
            require(image_features is not None and image_features.shape==(b,features(self.config.merge),64),'image features required')
            slots=torch.arange(past,past+n,device=ids.device).expand(b,-1)-3
            require(not bool((mask&((slots<0)|(slots>=features(self.config.merge)))).any()),'image slots')
            batch=torch.arange(b,device=ids.device)[:,None].expand_as(ids);x=x.clone();x[mask]=image_features[batch[mask],slots[mask]]
        pos=positions_for(ids,self.config.merge,past,self.config.spatial)
        key_valid=valid if cache is None else torch.cat([cache['valid'],valid],1)
        causal=torch.arange(past+n,device=ids.device)[None,:]<=torch.arange(past,past+n,device=ids.device)[:,None]
        allowed=valid[:,:,None]&key_valid[:,None,:]&causal[None]
        states=[];layers=[];x=x*valid[...,None]
        for i,block in enumerate(self.blocks):
            x,kv=block(x,pos,allowed,None if cache is None else cache['layers'][i]);x=x*valid[...,None];states.append(x);layers.append(kv)
        logits=F.linear(self.norm(x),self.embedding.weight)
        return {'logits':logits,'states':states,'cache':{'layers':layers,'valid':key_valid},'image_features':image_features}

def supervised_loss(logits,labels):
    require(logits.shape[:2]==labels.shape,'label shape');mask=labels.ne(-100)
    if not bool(mask.any()):return None,0
    require(bool(((labels[mask]>=0)&(labels[mask]<VOCAB)).all()),'label range')
    return F.cross_entropy(logits[mask],labels[mask]),int(mask.sum())

class Draft(nn.Module):
    def __init__(self,target):
        super().__init__();self.fc=nn.Linear(128,64,bias=False);self.context_norm=RMS(64);self.mask=nn.Parameter(torch.empty(64));nn.init.normal_(self.mask,std=.02)
        self.blocks=nn.ModuleList([Block(qk_norm=True) for _ in range(2)]);self.norm=RMS(64)
        for dst,src in zip(self.blocks,target.blocks[-2:]):
            result=dst.load_state_dict(src.state_dict(),strict=False)
            require(set(result.missing_keys)=={'attn.qnorm.weight','attn.knorm.weight'} and not result.unexpected_keys,'draft initialization')
        self.norm.load_state_dict(target.norm.state_dict())
    def forward(self,target,ids,states,valid,anchors):
        require(not any(p.requires_grad for p in target.parameters()),'freeze target before draft')
        require(anchors.ndim==2 and anchors.shape[0]==ids.shape[0] and anchors.dtype==torch.long,'anchors')
        require(states[0].shape==states[3].shape==(*ids.shape,64),'target states')
        b,t=ids.shape;k=anchors.shape[1];require(k>0 and k<=8,'anchor budget')
        require(bool(((anchors>=0)&(anchors<t)).all()) and bool(valid.gather(1,anchors).all()),'valid anchors')
        require(all(len(set(row))==k for row in anchors.tolist()),'anchors without replacement')
        context=self.context_norm(self.fc(torch.cat([states[0].detach(),states[3].detach()],-1)))
        blocks=self.mask.view(1,1,1,64).expand(b,k,4,64).clone()
        blocks[:,:,0]=target.embedding(ids.gather(1,anchors)).detach()
        x=blocks.reshape(b,k*4,64)
        seq=(anchors[:,:,None]+torch.arange(4,device=ids.device)).reshape(b,k*4);pos=seq[...,None].expand(-1,-1,4)
        context_pos=torch.arange(t,device=ids.device).view(1,t,1).expand(b,t,4)
        anchor_per_query=anchors.repeat_interleave(4,1)
        before=(torch.arange(t,device=ids.device)[None,None,:]<anchor_per_query[:,:,None])&valid[:,None,:]
        same_block=(torch.arange(k*4,device=ids.device)//4)[:,None]==(torch.arange(k*4,device=ids.device)//4)[None,:]
        allowed=torch.cat([before,same_block[None].expand(b,-1,-1)],-1)
        for block in self.blocks:x=block.draft(x,context,pos,context_pos,allowed)
        return F.linear(self.norm(x),target.embedding.weight.detach()).reshape(b,k,4,VOCAB)

def draft_loss(logits,ids,supervised,anchors):
    b,k,block,vocab=logits.shape;require(block==4 and vocab==VOCAB,'draft block')
    indexes=anchors[:,:,None]+torch.arange(4,device=ids.device);safe=indexes.clamp_max(ids.shape[1]-1)
    truth=ids[:,None,:].expand(-1,k,-1).gather(2,safe)
    mask=supervised[:,None,:].expand(-1,k,-1).gather(2,safe)&(indexes<ids.shape[1])
    mask[:,:,0]=False;offset=torch.arange(4,device=ids.device,dtype=logits.dtype)
    weight=mask*torch.exp(-torch.clamp(offset-1,min=0)/2);denom=weight.sum()
    if not bool(mask.any()):return None,{'valid_slots':0,'weight_sum':0.,'accuracy':None}
    ce=F.cross_entropy(logits.reshape(-1,VOCAB),truth.reshape(-1),reduction='none').reshape(b,k,4)
    return (ce*weight).sum()/denom,{'valid_slots':int(mask.sum()),'weight_sum':float(denom),'accuracy':float((logits.argmax(-1)==truth)[mask].float().mean())}
