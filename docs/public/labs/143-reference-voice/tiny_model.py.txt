"""Original reference-conditioned AR, invertible latent model and feature flow. No real voices."""
import math
import torch
from torch import nn
from common import require,integer
CALLS={k:0 for k in ['AR_forward','encoder_forward','Classifier_forward','VAE_forward','VAE_encode','VAE_decode','coupling_forward','coupling_inverse','Flow_forward','backward','optimizer_updates']}

def collate(examples,pad=0,ref_pad=0,dtype=torch.float64):
    require(bool(examples),'Empty batch');n=max(len(e['features']) for e in examples)+pad;r=60+ref_pad;b=len(examples)
    x=torch.zeros(b,n,8,dtype=dtype);v=torch.zeros(b,n,dtype=torch.bool);ref=torch.zeros(b,r,8,dtype=dtype);rv=torch.zeros(b,r,dtype=torch.bool)
    for i,e in enumerate(examples):
        t=len(e['features']);rt=len(e['reference']['features']);x[i,:t]=torch.tensor(e['features'],dtype=dtype);v[i,:t]=True;ref[i,:rt]=torch.tensor(e['reference']['features'],dtype=dtype);rv[i,:rt]=True
    return {'features':x,'valid':v,'reference':ref,'reference_valid':rv,'symbols':torch.tensor([e['symbols'] for e in examples]),'pace':torch.tensor([e['pace'] for e in examples]),'voice':torch.tensor([e['voice'] for e in examples])}
class SpeakerEncoder(nn.Module):
    def __init__(self):
        super().__init__();self.input=nn.Linear(8,32);self.c1=nn.Conv1d(32,64,3,padding=1);self.c2=nn.Conv1d(64,64,3,padding=1);self.output=nn.Linear(64,16)
    def forward(self,x,valid):
        CALLS['encoder_forward']+=1;require(valid.any(1).all().item(),'Empty reference');mask=valid[:,None].to(x.dtype);y=self.input(x*valid[...,None]).transpose(1,2)*mask
        y=torch.nn.functional.gelu(self.c1(y))*mask;y=torch.nn.functional.gelu(self.c2(y))*mask;return self.output(y.sum(-1)/mask.sum(-1))
class Classifier(nn.Module):
    def __init__(self):super().__init__();self.config={'kind':'Encoder','voices':12};self.encoder=SpeakerEncoder();self.head=nn.Linear(16,12)
    def forward(self,b):CALLS['Classifier_forward']+=1;return self.head(self.encoder(b['reference'],b['reference_valid']))
class Block(nn.Module):
    def __init__(self):
        super().__init__();self.n1=nn.LayerNorm(64);self.n2=nn.LayerNorm(64);self.attn=nn.MultiheadAttention(64,4,dropout=.1,batch_first=True);self.ff=nn.Sequential(nn.Linear(64,128),nn.GELU(),nn.Linear(128,64));self.drop=nn.Dropout(.1)
    def forward(self,x,valid,mask):
        y=self.n1(x);x=x+self.drop(self.attn(y,y,y,key_padding_mask=~valid,attn_mask=mask,need_weights=False)[0]);return (x+self.drop(self.ff(self.n2(x))))*valid[...,None]
class ReferenceAR(nn.Module):
    def __init__(self,mode='joint'):
        super().__init__();require(mode in ['joint','frozen','prompt'],'Unknown AR mode');self.config={'kind':'AR','mode':mode,'hidden':64,'layers':2,'heads':4,'ffn':128,'dropout':.1,'features':8,'condition':16,'positions':256};self.mode=mode
        self.encoder=SpeakerEncoder() if mode!='prompt' else None
        if mode=='frozen':self.encoder.requires_grad_(False)
        self.condition=nn.Linear(16,64) if mode!='prompt' else None;self.text=nn.Embedding(8,64);self.pace=nn.Embedding(2,64);self.input=nn.Linear(8,64);self.position=nn.Embedding(256,64);self.bos=nn.Parameter(torch.zeros(64));self.blocks=nn.ModuleList([Block(),Block()]);self.norm=nn.LayerNorm(64);self.output=nn.Linear(64,8)
    def forward(self,b,condition=None):
        CALLS['AR_forward']+=1;x=b['features'];n,t,_=x.shape
        if self.mode=='prompt':prefix=self.input(b['reference'][:,:60]*b['reference_valid'][:,:60,None]);pv=b['reference_valid'][:,:60]
        else:
            cond=self.encoder(b['reference'],b['reference_valid']) if condition is None else condition
            prefix=self.condition(cond)[:,None];pv=torch.ones(n,1,dtype=torch.bool,device=x.device)
        prefix=torch.cat([prefix,self.text(b['symbols']),self.pace(b['pace'])[:,None]],1);pv=torch.cat([pv,torch.ones(n,13,dtype=torch.bool,device=x.device)],1);p=prefix.shape[1];require(p+t<=256,'Position budget exceeded')
        shifted=torch.cat([self.bos.expand(n,1,64),self.input(x[:,:-1])],1);h=torch.cat([prefix,shifted],1)+self.position(torch.arange(p+t,device=x.device))[None];valid=torch.cat([pv,b['valid']],1)
        mask=torch.ones(p+t,p+t,dtype=torch.bool,device=x.device);mask[:p,:p]=False;mask[p:,:p]=False;mask[p:,p:]=torch.triu(torch.ones(t,t,dtype=torch.bool,device=x.device),1)
        for block in self.blocks:h=block(h,valid,mask)
        h=self.norm(h[:,p:]);return self.output(h),h
    @torch.no_grad()
    def sample(self,b,frames,condition=None):
        require(integer(frames,1,60),'Frames1..60 only');pred=[];states=[]
        for t in range(frames):
            x=torch.stack(pred+[torch.zeros(8,dtype=b['features'].dtype,device=b['features'].device)],0)[None]
            local={**b,'features':x,'valid':torch.ones(1,t+1,dtype=torch.bool,device=x.device)};y,h=self(local,condition);pred.append(y[0,-1]);states.append(h[0,-1])
        return torch.stack(pred)[None],torch.stack(states)[None]
class Coupling(nn.Module):
    def __init__(self,swap):super().__init__();self.swap=swap;self.net=nn.Sequential(nn.Linear(2,32),nn.Tanh(),nn.Linear(32,4))
    def _split(self,z):return (z[...,2:],z[...,:2]) if self.swap else (z[...,:2],z[...,2:])
    def _join(self,a,b):return torch.cat([b,a],-1) if self.swap else torch.cat([a,b],-1)
    def forward(self,z,inverse=False):
        CALLS['coupling_inverse' if inverse else 'coupling_forward']+=1;a,b=self._split(z);s,t=self.net(a).chunk(2,-1);s=.5*torch.tanh(s);out=(b-t)*torch.exp(-s) if inverse else b*torch.exp(s)+t
        return self._join(a,out),(-s if inverse else s).sum(-1)
class LatentModel(nn.Module):
    def __init__(self,mode='flow'):
        super().__init__();require(mode in ['plain','flow'],'Unknown latent mode');self.config={'kind':'Latent','mode':mode,'latent':4,'width':32,'couplings':2 if mode=='flow' else 0};self.enc=nn.Sequential(nn.Linear(8,32),nn.GELU(),nn.Linear(32,32),nn.GELU(),nn.Linear(32,8));self.dec=nn.Sequential(nn.Linear(4,32),nn.GELU(),nn.Linear(32,32),nn.GELU(),nn.Linear(32,8));self.couplings=nn.ModuleList([Coupling(False),Coupling(True)] if mode=='flow' else [])
    def encode(self,x):
        CALLS['VAE_encode']+=1;mu,raw=self.enc(x).chunk(2,-1);return mu,2*torch.tanh(raw/2)
    def transform(self,z,inverse=False):
        logdet=torch.zeros_like(z[...,0]);layers=list(reversed(self.couplings)) if inverse else self.couplings
        for layer in layers:z,ld=layer(z,inverse);logdet=logdet+ld
        return z,logdet
    def decode(self,z):CALLS['VAE_decode']+=1;return self.dec(z)
    def forward(self,x,epsilon):
        CALLS['VAE_forward']+=1;mu,logstd=self.encode(x);z=mu+torch.exp(logstd)*epsilon;u,ld=self.transform(z);logq=(-.5*epsilon.square()-logstd-.5*math.log(2*math.pi)).sum(-1);logp=(-.5*u.square()-.5*math.log(2*math.pi)).sum(-1);kl=logq-ld-logp
        if not self.couplings:kl=.5*(mu.square()+torch.exp(2*logstd)-1-2*logstd).sum(-1)
        return self.decode(z),kl,z
class LatentFlow(nn.Module):
    def __init__(self):super().__init__();self.config={'kind':'Flow','latent':4,'condition':64,'width':64};self.net=nn.Sequential(nn.Linear(71,64),nn.SiLU(),nn.Linear(64,64),nn.SiLU(),nn.Linear(64,4))
    def forward(self,x,t,condition):
        CALLS['Flow_forward']+=1;pos=(torch.arange(x.shape[1],dtype=x.dtype,device=x.device)/60)[None,:,None].expand(x.shape[0],-1,-1);time=torch.stack([t,t*t],-1)[:,None].expand(-1,x.shape[1],-1);return self.net(torch.cat([x,condition,time,pos],-1))
class Adaptation(nn.Module):
    def __init__(self,ar,initial,voice):
        super().__init__();require(ar.mode!='prompt','PVC requires acondition-based AR');self.config={'kind':'PVC','voice':voice,'AR_config':ar.config};self.ar=ar.requires_grad_(False);self.embedding=nn.Parameter(initial.detach().clone())
    def train(self,mode=True):super().train(mode);self.ar.eval();return self
    def forward(self,b):return self.ar(b,self.embedding.expand(b['features'].shape[0],-1))[0]
def mse(pred,target,valid,total=None):
    den=int(valid.sum())*target.shape[-1] if total is None else total;require(den>0,'Positive global denominator required');return (pred-target).square()[valid].sum()/den
def latent_loss(output,b,totals=None):
    y,kl,_=output;frames=int(b['valid'].sum());ds,df=totals or (frames*8,frames);return mse(y,b['features'],b['valid'],ds)+.01*kl[b['valid']].sum()/df
def random_like(b,seed,latent=False):
    g=torch.Generator().manual_seed(seed);shape=(*b['features'].shape[:2],4 if latent else 8);return torch.randn(shape,generator=g,dtype=b['features'].dtype)
def flow_example(clean,seed):
    g=torch.Generator().manual_seed(seed);t=torch.rand(clean.shape[0],generator=g,dtype=clean.dtype);noise=torch.randn(clean.shape,generator=g,dtype=clean.dtype);return (1-t[:,None,None])*noise+t[:,None,None]*clean,t,clean-noise
def backward(loss):require(torch.isfinite(loss).item(),'Nonfinite loss');loss.backward();CALLS['backward']+=1
def trainable(model):return [p for p in model.parameters() if p.requires_grad]
def optimizer(model,lr=3e-4):return torch.optim.AdamW(trainable(model),lr=lr,betas=(.9,.95),weight_decay=.01)
def update(opt,model):
    ps=trainable(model);require(all(p.grad is None or torch.isfinite(p.grad).all().item() for p in ps),'Nonfinite gradient');torch.nn.utils.clip_grad_norm_(ps,1.);opt.step();CALLS['optimizer_updates']+=1
