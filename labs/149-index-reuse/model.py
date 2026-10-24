"""Original small MLA/index-reuse/iHC model. No upstream model import.

Selected attention gathers positions; index scores and optional KL teachers
still have quadratic components. Float64 is supported for numerical checks;
ordinary lower precision uses float32 gate/norm/probability accumulation.
"""
from dataclasses import dataclass,asdict
import math,contextlib
import torch
from torch import nn
import torch.nn.functional as F
import codec,cache as cache_ops
from common import require,integer,digest
COUNTERS={k:0 for k in ['forward_attempts','forward_completed','indexer_calls','teacher_calls','selected_valid_head_positions','allocated_gather_head_slots']}
def acc_dtype(x):return torch.float64 if x.dtype==torch.float64 else torch.float32
@dataclass(frozen=True)
class Config:
 hidden:int=64
 layers:int=6
 heads:int=4
 q_rank:int=32
 kv_rank:int=24
 nope_dim:int=12
 rope_dim:int=4
 value_dim:int=16
 index_heads:int=2
 index_dim:int=8
 top_k:int=16
 ffn:int=128
 streams:int=4
 indexer_types:tuple=('F','S','S','F','S','S')
 vocab:int=codec.VOCAB
 context:int=2048
 eps:float=1e-5
 hc_eps:float=1e-6
 theta:float=10000000.
 def check(self):
  for name in ['hidden','layers','heads','q_rank','kv_rank','nope_dim','rope_dim','value_dim','index_heads','index_dim','top_k','ffn','streams','vocab','context']:require(integer(getattr(self,name),1,100000),name)
  require(self.streams in (1,4) and type(self.indexer_types) in (tuple,list) and len(self.indexer_types)==self.layers and self.indexer_types[0]=='F' and set(self.indexer_types)<=set('FS'),'Layer/stream layout');require(self.rope_dim%2==0 and self.rope_dim<=self.index_dim and self.vocab==codec.VOCAB,'Dimensions')
  require(all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in [self.eps,self.theta]) and type(self.hc_eps) in (int,float) and math.isfinite(self.hc_eps) and self.hc_eps>=0,'Scales')
class RMS(nn.Module):
 def __init__(self,d,eps):super().__init__();self.weight=nn.Parameter(torch.ones(d));self.eps=eps
 def forward(self,x):
  a=x.to(acc_dtype(x));return (a*torch.rsqrt(a.square().mean(-1,keepdim=True)+self.eps)).to(x.dtype)*self.weight.to(x.dtype)
def rope(x,positions,theta):
 d=x.shape[-1];dtype=acc_dtype(x);freq=theta**(-torch.arange(0,d,2,device=x.device,dtype=dtype)/d);a=positions.to(dtype)[...,None]*freq;c=torch.cat([a.cos(),a.cos()],-1);s=torch.cat([a.sin(),a.sin()],-1)
 while c.ndim<x.ndim:c=c.unsqueeze(-2);s=s.unsqueeze(-2)
 left,right=x.chunk(2,-1);return x*c.to(x.dtype)+torch.cat([-right,left],-1)*s.to(x.dtype)
def stable_select(scores,allowed,k):
 require(scores.ndim==3 and scores.shape==allowed.shape and allowed.dtype==torch.bool and integer(k,1),'Selection shape')
 width=min(k,scores.shape[-1]);order=torch.argsort(scores.masked_fill(~allowed,float('-inf')),dim=-1,descending=True,stable=True)[...,:width];return order.masked_fill(~allowed.gather(-1,order),-1)
class Hyper(nn.Module):
 def __init__(self,c,head=False):
  super().__init__();self.c=c;self.head=head;n=c.streams;self.fn=nn.Parameter(torch.empty(n if head else 2*n,n*c.hidden));self.base=nn.Parameter(torch.zeros(n if head else 2*n));self.scale=nn.Parameter(torch.full((1 if head else 2,),.01))
  nn.init.normal_(self.fn,std=.02)
  with torch.no_grad():self.base[:n].fill_(-math.log(max(n-1,1)))
 def forward(self,x):
  c=self.c;a=x.to(acc_dtype(x));flat=a.flatten(-2);mixed=F.linear(flat,self.fn.to(a.dtype))*torch.rsqrt(flat.square().mean(-1,keepdim=True)+c.eps);n=c.streams
  pre=torch.sigmoid(mixed[...,:n]*self.scale[0].to(a.dtype)+self.base[:n].to(a.dtype))+c.hc_eps;read=(pre[...,None]*a).sum(-2).to(x.dtype)
  if self.head:return read
  post=2*torch.sigmoid(mixed[...,n:]*self.scale[1].to(a.dtype)+self.base[n:].to(a.dtype))+c.hc_eps;return read,post
class Indexer(nn.Module):
 def __init__(self,c):
  super().__init__();self.c=c;self.query=nn.Linear(c.q_rank,c.index_heads*c.index_dim,bias=False);self.key=nn.Linear(c.hidden,c.index_dim,bias=False);self.norm=nn.LayerNorm(c.index_dim,eps=c.eps);self.weight=nn.Linear(c.hidden,c.index_heads,bias=False)
 def forward(self,x,q_latent,pos,old=None):
  COUNTERS['indexer_calls']+=1;c=self.c;b,t,_=x.shape;q=self.query(q_latent).view(b,t,c.index_heads,c.index_dim);q=torch.cat([q[...,:-c.rope_dim],rope(q[...,-c.rope_dim:],pos,c.theta)],-1);k=self.norm(self.key(x));k=torch.cat([k[...,:-c.rope_dim],rope(k[...,-c.rope_dim:],pos,c.theta)],-1)
  if old is not None:k=torch.cat([old,k],1)
  dtype=acc_dtype(x);dots=torch.einsum('bthd,bsd->bths',q.to(dtype),k.to(dtype)).relu();weights=self.weight(x).to(dtype)/(c.index_heads*c.index_dim)**.5;scores=(dots*weights[...,None]).sum(-2);return scores,k
class Attention(nn.Module):
 def __init__(self,c,full):
  super().__init__();self.c=c;self.q_a=nn.Linear(c.hidden,c.q_rank,bias=False);self.q_norm=RMS(c.q_rank,c.eps);self.q_b=nn.Linear(c.q_rank,c.heads*(c.nope_dim+c.rope_dim),bias=False);self.kv_a=nn.Linear(c.hidden,c.kv_rank+c.rope_dim,bias=False);self.kv_norm=RMS(c.kv_rank,c.eps);self.kv_b=nn.Linear(c.kv_rank,c.heads*(c.nope_dim+c.value_dim),bias=False);self.gate=nn.Linear(c.hidden,c.heads*c.value_dim,bias=False);self.out=nn.Linear(c.heads*c.value_dim,c.hidden,bias=False);self.sink=nn.Parameter(torch.zeros(c.heads));self.indexer=Indexer(c) if full else None
 def forward(self,x,valid,pos,allowed,donor=None,old=None,collect_kl=False,dense=False):
  c=self.c;b,t,_=x.shape;ql=self.q_norm(self.q_a(x));q=self.q_b(ql).view(b,t,c.heads,c.nope_dim+c.rope_dim);q=torch.cat([q[...,:c.nope_dim],rope(q[...,c.nope_dim:],pos,c.theta)],-1);kv=self.kv_a(x);latent=self.kv_norm(kv[...,:c.kv_rank]);kr=rope(kv[...,c.kv_rank:],pos,c.theta)
  if old is not None:latent=torch.cat([old['latent'],latent],1);kr=torch.cat([old['rotary'],kr],1)
  s=latent.shape[1];expanded=self.kv_b(latent).view(b,s,c.heads,c.nope_dim+c.value_dim);keys=torch.cat([expanded[...,:c.nope_dim],kr[:,:,None].expand(-1,-1,c.heads,-1)],-1);values=expanded[...,c.nope_dim:];scores=None;ik=None
  if self.indexer is not None:
   with contextlib.nullcontext() if collect_kl else torch.no_grad():scores,ik=self.indexer(x,ql,pos,None if old is None else old['index'])
   selected=stable_select(scores.detach(),allowed,c.top_k)
  else:
   require(isinstance(donor,torch.Tensor) and donor.dtype==torch.long and donor.shape[:2]==(b,t),'Shared layer needs current query indices');selected=donor
  if dense:selected=stable_select(torch.zeros_like(allowed,dtype=x.dtype),allowed,s)
  count=selected.shape[-1];chosen=selected.clamp_min(0);bi=torch.arange(b,device=x.device)[:,None,None];sk=keys[bi,chosen];sv=values[bi,chosen];dtype=acc_dtype(x);a=torch.einsum('bthd,btkhd->bthk',q.to(dtype),sk.to(dtype))/(c.nope_dim+c.rope_dim)**.5;a=a.masked_fill((selected<0)[:,:,None],float('-inf'));sink=self.sink.to(dtype)[None,None,:,None].expand(b,t,-1,1);prob=torch.cat([a,sink],-1).softmax(-1)[...,:count];read=torch.einsum('bthk,btkhd->bthd',prob,sv.to(dtype)).to(x.dtype);read=read*torch.sigmoid(self.gate(x).view(b,t,c.heads,c.value_dim));out=self.out(read.reshape(b,t,-1))*valid[...,None]
  COUNTERS['selected_valid_head_positions']+=int((selected>=0).sum())*c.heads;COUNTERS['allocated_gather_head_slots']+=b*t*count*c.heads;teacher=None;teacher_valid=None
  if collect_kl:
   COUNTERS['teacher_calls']+=1
   with torch.no_grad():
    dense_logits=torch.einsum('bthd,bshd->bths',q.detach().to(dtype),keys.detach().to(dtype))/(c.nope_dim+c.rope_dim)**.5;dense_logits=dense_logits.masked_fill(~allowed[:,:,None],float('-inf'));p=torch.cat([dense_logits,sink.detach()],-1).softmax(-1)[...,:s];mass=p.sum(-1,keepdim=True);teacher_valid=valid&(mass.squeeze(-1)>0).all(-1)&torch.isfinite(mass.squeeze(-1)).all(-1);conditional=p/mass.clamp_min(torch.finfo(dtype).tiny);teacher=conditional.mean(-2);teacher=torch.where(teacher_valid[...,None],teacher,torch.zeros_like(teacher))
  state={'latent':latent,'rotary':kr,'index':ik,'selected':selected[:,-1]};return out,state,selected,scores,teacher,teacher_valid
class FFN(nn.Module):
 def __init__(self,c):super().__init__();self.gate=nn.Linear(c.hidden,c.ffn,bias=False);self.up=nn.Linear(c.hidden,c.ffn,bias=False);self.down=nn.Linear(c.ffn,c.hidden,bias=False)
 def forward(self,x):return self.down(F.silu(self.gate(x))*self.up(x))
class Block(nn.Module):
 def __init__(self,c,full):
  super().__init__();self.c=c;self.pre=RMS(c.hidden,c.eps);self.post=RMS(c.hidden,c.eps);self.attn=Attention(c,full);self.ff=FFN(c);self.attn_hc=Hyper(c) if c.streams>1 else None;self.ff_hc=Hyper(c) if c.streams>1 else None
 def forward(self,x,valid,pos,allowed,donor,old,collect_kl,dense):
  c=self.c;residual=x
  if self.attn_hc is not None:read,post=self.attn_hc(x)
  else:read=x;post=None
  y,state,indices,scores,teacher,teacher_valid=self.attn(self.pre(read),valid,pos,allowed,donor,old,collect_kl,dense)
  if post is not None:x=(residual.to(acc_dtype(x))+post[...,None]*y.to(acc_dtype(x)).unsqueeze(-2)).to(x.dtype);x=x*valid[...,None,None];read,post=self.ff_hc(x);y=self.ff(self.post(read));x=(x.to(acc_dtype(x))+post[...,None]*y.to(acc_dtype(x)).unsqueeze(-2)).to(x.dtype)*valid[...,None,None]
  else:x=(residual+y)*valid[...,None];x=(x+self.ff(self.post(x)))*valid[...,None]
  return x,state,indices,scores,teacher,teacher_valid
def layout(valid,docs):
 require(valid.dtype==torch.bool and docs.dtype==torch.long and valid.ndim==2 and docs.shape==valid.shape,'Layout');require(bool((docs[~valid]==-1).all()),'Padding document');rows=[]
 for mask,ds in zip(valid.tolist(),docs.tolist()):
  last=-1;position=-1;row=[]
  for ok,doc in zip(mask,ds):
   if not ok:row.append(0);continue
   require(integer(doc,0) and doc>=last,'Documents cannot reenter');position=position+1 if doc==last else 0;last=doc;row.append(position)
  rows.append(row)
 return torch.tensor(rows,device=docs.device,dtype=torch.long)
class IndexReuseModel(nn.Module):
 pad_id=codec.PAD
 layout=staticmethod(layout)
 def __init__(self,cfg=None):
  super().__init__();self.cfg=cfg or Config();self.cfg.check();c=self.cfg;self.config_identity=digest(asdict(c));self.embedding=nn.Embedding(c.vocab,c.hidden,padding_idx=codec.PAD);self.blocks=nn.ModuleList([Block(c,k=='F') for k in c.indexer_types]);self.hc_head=Hyper(c,True) if c.streams>1 else None;self.norm=RMS(c.hidden,c.eps);self.head=nn.Linear(c.hidden,c.vocab,bias=False)
  for m in self.modules():
   if isinstance(m,(nn.Linear,nn.Embedding)):nn.init.normal_(m.weight,std=.03)
  with torch.no_grad():self.embedding.weight[codec.PAD].zero_()
 def forward(self,ids,valid=None,docs=None,cache=None,request='request',use_cache=False,collect_kl=False,dense=False,trace=False):
  COUNTERS['forward_attempts']+=1;c=self.cfg;require(isinstance(ids,torch.Tensor) and ids.dtype==torch.long and ids.ndim==2 and ids.shape[0]>0,'Input IDs');b,t=ids.shape;require(ids.device==self.embedding.weight.device and bool(((ids>=0)&(ids<c.vocab)).all()),'Input token/device');require(type(dense) is bool and type(use_cache) is bool and type(collect_kl) is bool and type(request) is str and 0<len(request)<=200,'Forward mode/owner')
  valid=ids!=codec.PAD if valid is None else valid;docs=torch.where(valid,0,-1) if docs is None else docs;require(isinstance(valid,torch.Tensor) and valid.dtype==torch.bool and valid.shape==ids.shape and valid.device==ids.device and torch.equal(valid,ids!=codec.PAD),'Valid mask');require(isinstance(docs,torch.Tensor) and docs.shape==ids.shape and docs.device==ids.device,'Document shape')
  require(cache is None or use_cache,'Cache needs use_cache');require(not use_cache or (not self.training and not torch.is_grad_enabled() and not collect_kl),'Caching requires eval/no_grad without teacher')
  if cache is not None:cache_ops.validate(self,cache,request,b,dense)
  oldn=0 if cache is None else cache['ids'].shape[1];require(oldn+t<=c.context,'Context limit');allids=ids if cache is None else torch.cat([cache['ids'],ids],1);allvalid=valid if cache is None else torch.cat([cache['valid'],valid],1);alldocs=docs if cache is None else torch.cat([cache['docs'],docs],1);positions=layout(allvalid,alldocs);pos=positions[:,oldn:];s=oldn+t
  if t==0:
   result={'logits':self.embedding.weight.new_empty(b,0,c.vocab),'index_loss':self.embedding.weight.new_zeros(()),'index_queries':0,'teacher_skipped_queries':0,'trace':[],'cache':None}
   if use_cache:
    if cache is not None:result['cache']=cache_ops.clone(cache)
    else:
     empty=self.embedding.weight;states=[{'latent':empty.new_empty(b,0,c.kv_rank),'rotary':empty.new_empty(b,0,c.rope_dim),'index':empty.new_empty(b,0,c.index_dim) if k=='F' else None,'selected':ids.new_empty(b,0)} for k in c.indexer_types];result['cache']=cache_ops.make(self,request,allids,allvalid,alldocs,positions,states,empty.new_zeros(b,c.vocab),dense)
   COUNTERS['forward_completed']+=1;return result
  allowed=valid[:,:,None]&allvalid[:,None,:]&(docs[:,:,None]==alldocs[:,None,:])&(torch.arange(s,device=ids.device)[None,None,:]<=torch.arange(oldn,s,device=ids.device)[None,:,None]);x=self.embedding(ids)*valid[...,None]
  if c.streams>1:x=x[:,:,None,:].expand(-1,-1,c.streams,-1).contiguous()
  states=[];traces=[];selected=None;groups=[];group=None
  for i,block in enumerate(self.blocks):
   x,state,selected,scores,teacher,teacher_valid=block(x,valid,pos,allowed,selected,None if cache is None else cache['layers'][i],collect_kl,dense);states.append(state)
   if trace:traces.append({'layer':i,'type':c.indexer_types[i],'selected':selected.detach().clone()})
   if collect_kl:
    if c.indexer_types[i]=='F':group={'scores':scores,'teachers':[],'ok':valid.clone()};groups.append(group)
    require(group is not None,'KL group');group['teachers'].append(teacher);group['ok']=group['ok']&teacher_valid
  logits=self.head(self.norm(self.hc_head(x) if self.hc_head is not None else x))*valid[...,None];loss=logits.new_zeros(());queries=0;skipped=0
  for group in groups:
   teacher=torch.stack(group['teachers']).mean(0).detach();scores=group['scores'].masked_fill(~allowed,float('-inf'));scores=torch.where(valid[...,None],scores,torch.zeros_like(scores));logp=scores.log_softmax(-1);logp=torch.where(allowed,logp,torch.zeros_like(logp));kl=(teacher*(teacher.clamp_min(torch.finfo(teacher.dtype).tiny).log()-logp)).sum(-1);ok=group['ok'];loss=loss+kl[ok].sum();queries+=int(ok.sum());skipped+=int((valid&~ok).sum())
  if queries:loss=loss/queries
  result={'logits':logits,'index_loss':loss,'index_queries':queries,'teacher_skipped_queries':skipped,'trace':traces,'cache':None}
  if use_cache:result['cache']=cache_ops.make(self,request,allids,allvalid,alldocs,positions,states,logits[:,-1],dense)
  COUNTERS['forward_completed']+=1;return result
def answer_loss(logits,labels,valid):
 require(isinstance(labels,torch.Tensor) and labels.dtype==torch.long and labels.shape==logits.shape[:2] and valid.dtype==torch.bool and valid.shape==labels.shape,'Loss shape');mask=labels!=-100;require(bool((~mask|valid).all()) and bool((mask.sum(-1)>0).all()),'Each sample needs valid supervision');require(bool(((labels[mask]>=0)&(labels[mask]<logits.shape[-1])).all()) and bool(torch.isfinite(logits).all()),'Loss token/finite')
 ce=F.cross_entropy(logits.to(acc_dtype(logits)).flatten(0,1),labels.flatten(),ignore_index=-100,reduction='none').view_as(labels);return (ce.sum(-1)/mask.sum(-1)).mean()
