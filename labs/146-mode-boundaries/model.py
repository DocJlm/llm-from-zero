"""Original small no-drop causal Dense/MoE. No pretrained architecture code imported."""
import math,hashlib
import torch
from torch import nn
import torch.nn.functional as F
from common import require,integer,digest
import codec
DEFAULT={'architecture':'moe','vocab':267,'hidden':64,'layers':4,'q_heads':4,'kv_heads':2,'head_dim':16,'ffn':96,'experts':8,'top_k':2,'context':256,'rope_theta':10000.,'norm_eps':1e-5}
def validate_config(config):
 require(isinstance(config,dict) and set(config)==set(DEFAULT),'Model config fields');c=dict(config);require(c['architecture'] in ['moe','dense'],'Architecture')
 for k in ['vocab','hidden','layers','q_heads','kv_heads','head_dim','ffn','context']:require(integer(c[k],1,16384),'Config integer '+k)
 require(c['vocab']==codec.VOCAB and c['head_dim']>=4 and c['head_dim']%2==0 and c['q_heads']%c['kv_heads']==0,'Vocab/head geometry');require(c['layers']<=32 and c['hidden']<=1024 and c['context']<=4096 and c['ffn']<=8192,'Teaching model bounds')
 if c['architecture']=='moe':require(integer(c['experts'],2,64) and integer(c['top_k'],1,c['experts']),'Expert geometry')
 else:require(c['experts']==0 and c['top_k']==0,'Dense has no routed experts')
 for k in ['rope_theta','norm_eps']:require(type(c[k]) in [float,int] and math.isfinite(c[k]) and c[k]>0,'Positive finite '+k)
 return c
def parameter_count(c):
 c=validate_config(c);h=c['hidden'];d=c['head_dim'];attn=h*(c['q_heads']+2*c['kv_heads'])*d+c['q_heads']*d*h;mlp=3*h*c['ffn']*(c['experts']+1 if c['architecture']=='moe' else 1);router=h*c['experts'];return c['vocab']*h+c['layers']*(attn+mlp+router+2*h+2*d)+h
class RMS(nn.Module):
 def __init__(self,n,eps):super().__init__();self.weight=nn.Parameter(torch.ones(n));self.eps=eps
 def forward(self,x):return (x.float()*torch.rsqrt(x.float().square().mean(-1,keepdim=True)+self.eps)).to(x.dtype)*self.weight
class FFN(nn.Module):
 def __init__(self,h,f):super().__init__();self.gate=nn.Linear(h,f,bias=False);self.up=nn.Linear(h,f,bias=False);self.down=nn.Linear(f,h,bias=False)
 def forward(self,x):return self.down(F.silu(self.gate(x))*self.up(x))
class FeedForward(nn.Module):
 def __init__(self,c):
  super().__init__();self.c=c;self.shared=FFN(c['hidden'],c['ffn'])
  if c['architecture']=='moe':self.router=nn.Linear(c['hidden'],c['experts'],bias=False);self.experts=nn.ModuleList([FFN(c['hidden'],c['ffn']) for _ in range(c['experts'])])
 def forward(self,x,mask):
  h=x.shape[-1];flat=x.reshape(-1,h);indices=mask.reshape(-1).nonzero().flatten();valid=flat[indices];result=torch.zeros_like(flat);n=len(indices)
  if not n:return result.reshape_as(x),x.sum()*0,{'valid_rows':0,'shared_rows':0,'routed_rows':0,'expert_rows':[0]*self.c['experts']}
  shared=self.shared(valid);aux=x.sum()*0;counts=[]
  if self.c['architecture']=='moe':
   probs=F.softmax(self.router(valid).float(),dim=-1);selected=torch.argsort(probs,dim=-1,descending=True,stable=True)[:,:self.c['top_k']];chosen=probs.gather(1,selected);weights=chosen/chosen.sum(-1,keepdim=True);routed=torch.zeros_like(shared)
   for i,expert in enumerate(self.experts):
    row,slot=(selected==i).nonzero(as_tuple=True);counts.append(len(row))
    if len(row):routed.index_add_(0,row,expert(valid[row])*weights[row,slot,None].to(shared.dtype))
   shared=shared+routed;frequency=torch.tensor(counts,dtype=probs.dtype,device=x.device)/(n*self.c['top_k']);aux=self.c['experts']*(frequency.detach()*probs.mean(0)).sum()
  result.index_copy_(0,indices,shared.to(flat.dtype));return result.reshape_as(x),aux,{'valid_rows':n,'shared_rows':n,'routed_rows':sum(counts),'expert_rows':counts}
def rotate(x,pos,theta):
 d=x.shape[-1];inv=1/(theta**(torch.arange(0,d,2,device=x.device,dtype=torch.float32)/d));angles=pos.float()[...,None]*inv;angles=torch.cat([angles,angles],-1)[:,None];half=torch.cat([-x[...,d//2:],x[...,:d//2]],-1);return x*angles.cos().to(x.dtype)+half*angles.sin().to(x.dtype)
class Block(nn.Module):
 def __init__(self,c):
  super().__init__();self.c=c;h=c['hidden'];d=c['head_dim'];self.norm1=RMS(h,c['norm_eps']);self.norm2=RMS(h,c['norm_eps']);self.q=nn.Linear(h,c['q_heads']*d,bias=False);self.k=nn.Linear(h,c['kv_heads']*d,bias=False);self.v=nn.Linear(h,c['kv_heads']*d,bias=False);self.o=nn.Linear(c['q_heads']*d,h,bias=False);self.qnorm=RMS(d,c['norm_eps']);self.knorm=RMS(d,c['norm_eps']);self.ff=FeedForward(c)
 def forward(self,x,mask,pos,past=None):
  b,t,h=x.shape;c=self.c;d=c['head_dim'];z=self.norm1(x);q=self.q(z).view(b,t,c['q_heads'],d).transpose(1,2);k=self.k(z).view(b,t,c['kv_heads'],d).transpose(1,2);v=self.v(z).view(b,t,c['kv_heads'],d).transpose(1,2);q=self.qnorm(rotate(q,pos,c['rope_theta']));k=self.knorm(rotate(k,pos,c['rope_theta']))
  if past is not None:k=torch.cat([past['k'].to(x.device),k],2);v=torch.cat([past['v'].to(x.device),v],2)
  key_positions=torch.arange(k.shape[2],device=x.device)[None] if past is not None else pos;key_valid=torch.ones((b,k.shape[2]),dtype=torch.bool,device=x.device) if past is not None else mask;allowed=(key_positions[:,None,:]<=pos[:,:,None])&key_valid[:,None,:];rep=c['q_heads']//c['kv_heads'];kk=k.repeat_interleave(rep,1);vv=v.repeat_interleave(rep,1);scores=(q@kk.transpose(-1,-2))/math.sqrt(d);scores=scores.masked_fill(~allowed[:,None],torch.finfo(scores.dtype).min);weights=scores.float().softmax(-1).to(vv.dtype);attn=(weights@vv).transpose(1,2).contiguous().view(b,t,-1);x=(x+self.o(attn))*mask[...,None];ff,aux,stats=self.ff(self.norm2(x),mask);x=(x+ff)*mask[...,None];return x,aux,stats,{'k':k.contiguous(),'v':v.contiguous()}
def tensor_hash(t):return hashlib.sha256(t.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()).hexdigest()
def cache_digest(cache):return digest({k:v for k,v in cache.items() if k not in ['layers','cache_sha256']}|{'layers':[{'k':tensor_hash(x['k']),'v':tensor_hash(x['v'])} for x in cache['layers']]})
def cache_metrics(cache):
 ts=[t for l in cache['layers'] for t in [l['k'],l['v']]];unique={t.untyped_storage().data_ptr():t.untyped_storage().nbytes() for t in ts};return {'length':cache['length'],'logical_bytes':sum(t.numel()*t.element_size() for t in ts),'unique_storage_bytes':sum(unique.values()),'unique_storages':len(unique)}
def validate_cache(cache,model,request_id):
 c=model.config;require(isinstance(cache,dict) and set(cache)=={'kind','config_sha256','model_sha256','request_id','length','layers','cache_sha256'},'Cache fields');require(cache['kind']=='cache146-v1' and cache['config_sha256']==digest(c) and cache['model_sha256']==model.identity() and cache['request_id']==request_id,'Cache identity');n=cache['length'];require(integer(n,1,c['context']) and isinstance(cache['layers'],list) and len(cache['layers'])==c['layers'],'Cache length/layers')
 for layer in cache['layers']:
  require(isinstance(layer,dict) and set(layer)=={'k','v'},'Cache layer fields')
  for t in layer.values():require(isinstance(t,torch.Tensor) and t.dtype==next(model.parameters()).dtype and list(t.shape)==[1,c['kv_heads'],n,c['head_dim']] and bool(torch.isfinite(t).all()) and t.is_contiguous() and t.untyped_storage().nbytes()==t.numel()*t.element_size(),'Cache tensor')
 require(cache_metrics(cache)['unique_storages']==2*c['layers'],'Cache aliases');require(cache_digest(cache)==cache['cache_sha256'],'Cache checksum')
class Model(nn.Module):
 def __init__(self,config=None):
  super().__init__();self.config=validate_config(DEFAULT if config is None else config);c=self.config;self.embedding=nn.Embedding(c['vocab'],c['hidden']);self.blocks=nn.ModuleList([Block(c) for _ in range(c['layers'])]);self.final_norm=RMS(c['hidden'],c['norm_eps']);self.apply(self._initialize)
 def _initialize(self,m):
  if isinstance(m,(nn.Linear,nn.Embedding)):nn.init.normal_(m.weight,mean=0.,std=.02)
 def identity(self):return digest({'config':self.config,'tensors':{k:tensor_hash(v) for k,v in self.state_dict().items()}})
 def forward(self,ids,mask=None,cache=None,use_cache=False,request_id=None):
  c=self.config;require(isinstance(ids,torch.Tensor) and ids.dtype==torch.long and ids.ndim==2 and ids.numel()>0 and bool(((ids>=0)&(ids<c['vocab'])).all()),'Input IDs');mask=ids.ne(codec.PAD) if mask is None else mask;require(isinstance(mask,torch.Tensor) and mask.dtype==torch.bool and mask.shape==ids.shape and mask.device==ids.device,'Mask');require(ids.shape[1]<=c['context'],'Input width')
  start=0
  if use_cache or cache is not None:
   require(not self.training and ids.shape[0]==1 and bool(mask.all()) and isinstance(request_id,str) and bool(request_id),'Cached inference contract')
   if cache is not None:validate_cache(cache,self,request_id);start=cache['length']
   require(start+ids.shape[1]<=c['context'],'Cache context overflow');pos=torch.arange(start,start+ids.shape[1],device=ids.device)[None]
  else:pos=(mask.long().cumsum(-1)-1).clamp_min(0)
  require(int(pos.max())<c['context'],'Position context overflow');x=self.embedding(ids)*mask[...,None];aux=[];stats=[];layers=[]
  for i,block in enumerate(self.blocks):x,a,s,l=block(x,mask,pos,None if cache is None else cache['layers'][i]);aux.append(a);stats.append(s);layers.append(l)
  logits=F.linear(self.final_norm(x),self.embedding.weight);out={'logits':logits,'aux':torch.stack(aux).mean(),'routing':stats}
  if use_cache:
   value={'kind':'cache146-v1','config_sha256':digest(c),'model_sha256':self.identity(),'request_id':request_id,'length':start+ids.shape[1],'layers':layers};value['cache_sha256']=cache_digest(value);out['cache']=value
  return out
def collate(rows,device='cpu',context=256):
 require(rows,'Empty batch');items=[codec.supervised(r['prompt'],r['mode'],r['answer'],r['certificate'],context) for r in rows];n=max(len(r['x']) for r in items);x=torch.full((len(rows),n),codec.PAD,dtype=torch.long,device=device);y=torch.full_like(x,-100);mask=torch.zeros_like(x,dtype=torch.bool);answer_mask=torch.zeros_like(mask)
 for i,r in enumerate(items):m=len(r['x']);x[i,:m]=torch.tensor(r['x'],device=device);y[i,:m]=torch.tensor(r['y'],device=device);mask[i,:m]=True;answer_mask[i,:m]=torch.tensor(r['answer_mask'],device=device)
 return x,y,mask,answer_mask
def loss_parts(result,labels,answer_mask,aux_weight=.01):
 require(type(aux_weight) in [float,int] and math.isfinite(aux_weight) and aux_weight>=0,'Aux weight');require(labels.dtype==torch.long and labels.shape==result['logits'].shape[:2] and answer_mask.dtype==torch.bool and answer_mask.shape==labels.shape,'Loss shapes');valid=labels.ne(-100);counts=valid.sum(-1);answer_counts=answer_mask.sum(-1);require(bool((counts>0).all()) and bool((answer_counts>0).all()) and bool((~answer_mask|valid).all()),'Zero/misaligned targets');raw=F.cross_entropy(result['logits'].float().reshape(-1,codec.VOCAB),labels.reshape(-1),ignore_index=-100,reduction='none').view_as(labels);ce=(raw.sum(-1)/counts).mean();answer_ce=((raw*answer_mask).sum(-1)/answer_counts).mean();loss=ce+aux_weight*result['aux'];return loss,ce,answer_ce,{'samples':len(labels),'targets':int(counts.sum()),'answer_targets':int(answer_counts.sum())}
