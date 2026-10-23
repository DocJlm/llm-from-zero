"""Original explicit GQA/MoE/MTP teaching model; no upstream model import.

Q width may differ from residual width. MTP consumes (next embedding, prior
hidden) and predicts the token after next. Reference implementation, not an
optimized Hy3 reproduction. All full-model performance claims require timing.
"""
from dataclasses import dataclass,asdict
import math
import torch
from torch import nn
import torch.nn.functional as F
import codec,cache as cache_ops
from common import require,integer,digest
COUNTERS={k:0 for k in ['main_attempts','main_completed','draft_attempts','draft_completed','combined_attempts','combined_completed']}
@dataclass(frozen=True)
class Config:
 hidden:int=64
 layers:int=4
 q_heads:int=4
 kv_heads:int=2
 head_dim:int=24
 dense:int=192
 experts:int=8
 top_k:int=2
 expert_width:int=32
 vocab:int=codec.VOCAB
 context:int=1024
 eps:float=1e-5
 theta:float=11158840.
 route_scale:float=2.826
 def check(self):
  for n in ['hidden','layers','q_heads','kv_heads','head_dim','dense','experts','top_k','expert_width','vocab','context']:require(integer(getattr(self,n),1,100000),n)
  require(self.layers>=2 and self.head_dim%2==0 and self.q_heads%self.kv_heads==0 and self.top_k<=self.experts and self.vocab==codec.VOCAB,'Config shape');require(all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in [self.eps,self.theta,self.route_scale]),'Config scale')
class RMS(nn.Module):
 def __init__(self,d,eps):super().__init__();self.weight=nn.Parameter(torch.ones(d));self.eps=eps
 def forward(self,x):
  acc=x if x.dtype==torch.float64 else x.float();return (acc*torch.rsqrt(acc.square().mean(-1,keepdim=True)+self.eps)).to(x.dtype)*self.weight
def rope(x,positions,theta):
 dtype=x.dtype;acc=torch.float64 if dtype==torch.float64 else torch.float32;d=x.shape[-1];freq=theta**(-torch.arange(0,d,2,device=x.device,dtype=acc)/d);angles=positions.to(acc)[...,None]*freq;cs=torch.cat([angles.cos(),angles.cos()],-1)[:,None].to(dtype);sn=torch.cat([angles.sin(),angles.sin()],-1)[:,None].to(dtype);a,b=x.chunk(2,-1);return x*cs+torch.cat([-b,a],-1)*sn
class Attention(nn.Module):
 def __init__(self,cfg):
  super().__init__();self.cfg=cfg;h=cfg.hidden;d=cfg.head_dim;self.q=nn.Linear(h,cfg.q_heads*d,bias=False);self.k=nn.Linear(h,cfg.kv_heads*d,bias=False);self.v=nn.Linear(h,cfg.kv_heads*d,bias=False);self.out=nn.Linear(cfg.q_heads*d,h,bias=False);self.qnorm=RMS(d,cfg.eps);self.knorm=RMS(d,cfg.eps)
 def forward(self,x,valid,positions,allowed,old=None):
  b,t,_=x.shape;c=self.cfg;d=c.head_dim
  q=rope(self.qnorm(self.q(x).view(b,t,c.q_heads,d).transpose(1,2)),positions,c.theta);k=rope(self.knorm(self.k(x).view(b,t,c.kv_heads,d).transpose(1,2)),positions,c.theta);v=self.v(x).view(b,t,c.kv_heads,d).transpose(1,2)
  if old is not None:k=torch.cat([old[0],k],2);v=torch.cat([old[1],v],2)
  rep=c.q_heads//c.kv_heads;kr=k.repeat_interleave(rep,dim=1);vr=v.repeat_interleave(rep,dim=1);scores=q@kr.transpose(-2,-1)/(d**.5);scores=scores.masked_fill(~allowed[:,None],float('-inf'));scores=torch.where(valid[:,None,:,None],scores,torch.zeros_like(scores));acc=torch.float64 if scores.dtype==torch.float64 else torch.float32;prob=torch.softmax(scores,dim=-1,dtype=acc).to(x.dtype);y=(prob@vr).transpose(1,2).reshape(b,t,-1);return self.out(y)*valid[:,:,None],(k,v)
class MLP(nn.Module):
 def __init__(self,h,width):super().__init__();self.gate=nn.Linear(h,width,bias=False);self.up=nn.Linear(h,width,bias=False);self.down=nn.Linear(width,h,bias=False)
 def forward(self,x):return self.down(F.silu(self.gate(x))*self.up(x))
class MoE(nn.Module):
 def __init__(self,c):
  super().__init__();self.cfg=c;self.router=nn.Linear(c.hidden,c.experts,bias=False);self.experts=nn.ModuleList([MLP(c.hidden,c.expert_width) for _ in range(c.experts)]);self.shared=MLP(c.hidden,c.expert_width);self.register_buffer('expert_bias',torch.zeros(c.experts))
 def routing(self,x):
  acc=x if x.dtype==torch.float64 else x.float();w=self.router.weight.to(acc.dtype);p=torch.sigmoid(F.linear(acc,w));ids=torch.argsort(p+self.expert_bias.to(p.dtype),descending=True,stable=True,dim=-1)[...,:self.cfg.top_k];weights=p.gather(-1,ids);weights=weights/(weights.sum(-1,keepdim=True)+1e-20)*self.cfg.route_scale;return ids,weights.to(x.dtype)
 def forward(self,x):
  shape=x.shape;flat=x.reshape(-1,shape[-1]);ids,w=self.routing(flat);out=torch.zeros_like(flat)
  for i,expert in enumerate(self.experts):
   tokens,slots=torch.where(ids==i)
   if tokens.numel():out=out.index_add(0,tokens,expert(flat[tokens])*w[tokens,slots,None])
  return (out+self.shared(flat)).reshape(shape)
class Block(nn.Module):
 def __init__(self,c,sparse):super().__init__();self.pre=RMS(c.hidden,c.eps);self.attn=Attention(c);self.post=RMS(c.hidden,c.eps);self.ff=MoE(c) if sparse else MLP(c.hidden,c.dense)
 def forward(self,x,valid,pos,allowed,old=None):
  y,kv=self.attn(self.pre(x),valid,pos,allowed,old);x=(x+y)*valid[:,:,None];return (x+self.ff(self.post(x)))*valid[:,:,None],kv
def layout(valid,docs,offset=0):
 require(valid.dtype==torch.bool and docs.dtype==torch.long and valid.ndim==2 and docs.shape==valid.shape,'Layout dtype/shape');require(torch.all(docs[~valid]==-1).item(),'Padding docs must be -1');values=[]
 for ms,ds in zip(valid.tolist(),docs.tolist()):
  last=-1;pos=offset-1;row=[]
  for ok,doc in zip(ms,ds):
   if not ok:row.append(0);continue
   require(type(doc) is int and doc>=0 and doc>=last,'Documents must increase, never reenter')
   pos=pos+1 if doc==last else offset;last=doc;row.append(pos)
  values.append(row)
 return torch.tensor(values,device=docs.device,dtype=torch.long)
class RuleDraftModel(nn.Module):
 def __init__(self,cfg=None):
  super().__init__();self.cfg=cfg or Config();self.cfg.check();c=self.cfg;self.config_identity=digest(asdict(c));self.embedding=nn.Embedding(c.vocab,c.hidden,padding_idx=codec.PAD);self.blocks=nn.ModuleList([Block(c,i>0) for i in range(c.layers)]);self.final=RMS(c.hidden,c.eps);self.head=nn.Linear(c.hidden,c.vocab,bias=False);self.enorm=RMS(c.hidden,c.eps);self.hnorm=RMS(c.hidden,c.eps);self.eh=nn.Linear(2*c.hidden,c.hidden,bias=False);self.mtp=Block(c,True);self.mtp_final=RMS(c.hidden,c.eps)
  for module in self.modules():
   if isinstance(module,(nn.Linear,nn.Embedding)):nn.init.normal_(module.weight,std=.03)
  with torch.no_grad():self.embedding.weight[codec.PAD].zero_()
 def _prepare(self,ids,valid,docs,positions,cache,request,kind):
  require(ids.dtype==torch.long and ids.ndim==2 and ids.shape[1]>0,'IDs shape');require(ids.device==self.embedding.weight.device,'Input device');require(((ids>=0)&(ids<self.cfg.vocab)).all().item(),'Token range')
  if valid is None:valid=ids!=codec.PAD
  require(valid.dtype==torch.bool and valid.shape==ids.shape and valid.device==ids.device,'Input mask');require(torch.all(ids[~valid]==codec.PAD).item() and torch.all(ids[valid]!=codec.PAD).item(),'Padding identity')
  if docs is None:docs=torch.where(valid,torch.zeros_like(ids),torch.full_like(ids,-1))
  require(docs.device==ids.device,'Docs device');past=0
  if cache is not None:
   require(not self.training and not torch.is_grad_enabled(),'Cache is inference-only');cache_ops.validate(self,cache,kind,request,ids.shape[0]);past=cache['valid'].shape[1];fullvalid=torch.cat([cache['valid'],valid],1);fulldocs=torch.cat([cache['docs'],docs],1)
  else:fullvalid=valid;fulldocs=docs
  require(fullvalid.shape[1]<=self.cfg.context,'Context exceeded');allpos=layout(fullvalid,fulldocs,0 if kind=='main' else 1);pos=allpos[:,past:]
  if kind=='mtp':
   if positions is None:
    rows=[]
    for b in range(ids.shape[0]):
     last=-1;step=0
     if cache is not None:
      for ok,doc,p in zip(cache['valid'][b].tolist(),cache['docs'][b].tolist(),cache['positions'][b].tolist()):
       if ok:last=doc;step=p
     row=[]
     for ok,doc in zip(valid[b].tolist(),docs[b].tolist()):
      if not ok:row.append(0);continue
      step=step+1 if doc==last else 1;last=doc;row.append(step)
     rows.append(row)
    pos=torch.tensor(rows,device=ids.device,dtype=torch.long)
   else:
    require(positions.dtype==torch.long and positions.shape==ids.shape and positions.device==ids.device,'MTP position shape');pos=positions
   allpos=pos if cache is None else torch.cat([cache['positions'],pos],1)
   require(torch.all(allpos[~fullvalid]==0).item(),'MTP padding positions')
   for ms,ds,ps in zip(fullvalid.tolist(),fulldocs.tolist(),allpos.tolist()):
    last=-1;step=0
    for ok,doc,p in zip(ms,ds,ps):
     if not ok:continue
     require(1<=p<self.cfg.context and (doc!=last or p>step),'MTP consumed positions must increase within document');last=doc;step=p
  fullids=ids if cache is None else torch.cat([cache['ids'],ids],1)
  for ts,vs,ds in zip(fullids.tolist(),fullvalid.tolist(),fulldocs.tolist()):
   ended=set()
   for token,ok,doc in zip(ts,vs,ds):
    if not ok:continue
    require(doc not in ended,'Token after EOS in same document')
    if token==codec.EOS:require(kind=='main','MTP cannot consume EOS');ended.add(doc)
  if positions is not None:require(positions.dtype==torch.long and positions.shape==ids.shape and torch.equal(positions,pos),'Position identity')
  if cache is not None:require(torch.equal(cache['positions'],allpos[:,:past]),'Cached position identity')
  # Absolute slot mask plus same-document restriction; padding never becomes a key.
  causal=torch.arange(fullvalid.shape[1],device=ids.device)[None,:]<=torch.arange(past,past+ids.shape[1],device=ids.device)[:,None]
  allowed=valid[:,:,None]&fullvalid[:,None,:]&(docs[:,:,None]==fulldocs[:,None,:])&causal[None]
  return valid,docs,pos,fullvalid,fulldocs,allpos,allowed
 def main(self,ids,valid=None,docs=None,*,cache=None,request='main',use_cache=False):
  COUNTERS['main_attempts']+=1
  if use_cache:require(not self.training and not torch.is_grad_enabled(),'Cache is inference-only')
  valid,docs,pos,fv,fd,fp,allowed=self._prepare(ids,valid,docs,None,cache,request,'main');x=self.embedding(ids)*valid[:,:,None];kv=[]
  for i,block in enumerate(self.blocks):x,state=block(x,valid,pos,allowed,None if cache is None else cache['kv'][i]);kv.append(state)
  h=self.final(x)*valid[:,:,None];out={'logits':self.head(h),'hidden':h,'valid':valid,'docs':docs,'positions':pos}
  if use_cache:out['cache']=cache_ops.make(self,'main',request,ids if cache is None else torch.cat([cache['ids'],ids],1),fv,fd,fp,kv)
  COUNTERS['main_completed']+=1
  return out
 def draft(self,next_ids,previous_hidden,valid=None,docs=None,positions=None,*,cache=None,request='draft',use_cache=False):
  COUNTERS['draft_attempts']+=1
  if use_cache:require(not self.training and not torch.is_grad_enabled(),'Cache is inference-only')
  valid,docs,pos,fv,fd,fp,allowed=self._prepare(next_ids,valid,docs,positions,cache,request,'mtp');require(previous_hidden.shape==(*next_ids.shape,self.cfg.hidden) and previous_hidden.dtype==self.embedding.weight.dtype and previous_hidden.device==next_ids.device,'MTP hidden shape/dtype')
  e=self.embedding(next_ids);x=self.eh(torch.cat([self.enorm(e),self.hnorm(previous_hidden)],-1))*valid[:,:,None];x,kv=self.mtp(x,valid,pos,allowed,None if cache is None else cache['kv'][0]);h=self.mtp_final(x)*valid[:,:,None];out={'logits':self.head(h),'hidden':h,'valid':valid,'docs':docs,'positions':pos}
  if use_cache:out['cache']=cache_ops.make(self,'mtp',request,next_ids if cache is None else torch.cat([cache['ids'],next_ids],1),fv,fd,fp,[kv])
  COUNTERS['draft_completed']+=1
  return out
 def forward(self,ids,valid=None,docs=None):
  COUNTERS['combined_attempts']+=1
  main=self.main(ids,valid,docs);valid,docs,pos=main['valid'],main['docs'],main['positions'];pair=valid[:,:-1]&valid[:,1:]&(docs[:,:-1]==docs[:,1:])&(ids[:,1:]!=codec.EOS)
  nxt=torch.where(pair,ids[:,1:],torch.zeros_like(ids[:,1:]));dd=torch.where(pair,docs[:,1:],torch.full_like(docs[:,1:],-1));pp=torch.where(pair,pos[:,1:],torch.zeros_like(pos[:,1:]));mtp=self.draft(nxt,main['hidden'][:,:-1],pair,dd,pp)
  COUNTERS['combined_completed']+=1
  return {'main':main,'mtp':mtp}
def collate(samples,device='cpu'):
 require(bool(samples),'Empty batch');lengths=[len(s['input_ids'])+len(s['target_ids']) for s in samples];T=max(lengths);ids=torch.zeros(len(samples),T,dtype=torch.long,device=device);valid=torch.zeros_like(ids,dtype=torch.bool);supervised=torch.zeros_like(valid)
 for i,s in enumerate(samples):
  require(s['input_ids'] and s['input_ids'][-1]==codec.ASSISTANT,'Prompt boundary');codec.parse(s['target_ids'],s['mode']);seq=s['input_ids']+s['target_ids'];ids[i,:len(seq)]=torch.tensor(seq,device=device);valid[i,:len(seq)]=True;supervised[i,len(s['input_ids']):len(seq)]=True
 docs=torch.where(valid,torch.zeros_like(ids),torch.full_like(ids,-1));return {'ids':ids,'valid':valid,'docs':docs,'supervised':supervised}
def supervision_masks(batch):
 ids,valid,docs,sup=[batch[k] for k in ['ids','valid','docs','supervised']];require(ids.dtype==docs.dtype==torch.long and valid.dtype==sup.dtype==torch.bool and ids.ndim==2 and ids.shape==valid.shape==docs.shape==sup.shape,'Supervision shapes');require(torch.all(~sup|valid).item(),'Supervision on padding');require(ids.shape[1]>=3,'Sequence too short')
 mainmask=sup[:,1:]&valid[:,:-1]&valid[:,1:]&(docs[:,:-1]==docs[:,1:])&(ids[:,:-1]!=codec.EOS)
 auxmask=sup[:,2:]&valid[:,:-2]&valid[:,1:-1]&valid[:,2:]&(docs[:,:-2]==docs[:,1:-1])&(docs[:,1:-1]==docs[:,2:])&(ids[:,1:-1]!=codec.EOS)&(ids[:,:-2]!=codec.EOS)
 return mainmask,auxmask
def loss_terms(model,batch,aux_weight=.1):
 require(isinstance(aux_weight,(float,int)) and not isinstance(aux_weight,bool) and 0<=aux_weight<=1,'Aux weight');ids,valid,docs,sup=[batch[k] for k in ['ids','valid','docs','supervised']];mainmask,auxmask=supervision_masks(batch)
 nmain=mainmask.sum(1);naux=auxmask.sum(1);require(torch.all(nmain>0).item(),'Zero main supervision')
 output=model(ids,valid,docs)
 ce=F.cross_entropy(output['main']['logits'][:,:-1].transpose(1,2),ids[:,1:],reduction='none');ae=F.cross_entropy(output['mtp']['logits'][:,:-1].transpose(1,2),ids[:,2:],reduction='none');main=(ce*mainmask).sum(1)/nmain;aux=torch.zeros_like(main);nonzero=naux>0;aux[nonzero]=(ae*auxmask).sum(1)[nonzero]/naux[nonzero]
 return {'loss':(main+aux_weight*aux).mean(),'main_per_sample':main,'aux_per_sample':aux,'main_counts':nmain,'aux_counts':naux,'aux_empty_samples':int((~nonzero).sum()),'main_mask':mainmask,'aux_mask':auxmask,'output':output}
