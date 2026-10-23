"""Original hybrid causal model. FFN/RoPE structure adapted from book Lab146.

Independent sample boundaries are explicit resets. Ledger IDs in input text do
not trigger resets. Cache identity includes model, config, codec, code and owner.
"""
import math,hashlib
from pathlib import Path
import torch
from torch import nn
import torch.nn.functional as F
from common import require,integer,digest,file_sha
from state_block import StateBlock
import codec
DEFAULT={'mix':'hybrid','ffn_type':'moe','vocab':267,'hidden':64,'layers':4,'q_heads':4,'kv_heads':2,'head_dim':16,'ssm_heads':4,'ssm_head_dim':16,'state_dim':16,'ssm_groups':1,'conv_width':4,'ffn':96,'experts':8,'top_k':2,'context':512,'rope_theta':10000.,'norm_eps':1e-5}
def validate_config(config):
 require(isinstance(config,dict) and set(config)==set(DEFAULT),'Config fields');c=dict(config);require(c['mix'] in ['hybrid','attention','state'] and c['ffn_type'] in ['moe','dense'],'Model variants')
 for name in ['vocab','hidden','layers','q_heads','kv_heads','head_dim','ssm_heads','ssm_head_dim','state_dim','ssm_groups','conv_width','ffn','context']:require(integer(c[name],1,8192),'Config '+name)
 require(c['vocab']==codec.VOCAB and c['layers']==4 and c['hidden']<=512 and c['context']<=4096 and c['state_dim']<=256 and c['conv_width']<=16,'Teaching bounds')
 require(c['head_dim']%2==0 and c['q_heads']%c['kv_heads']==0 and c['ssm_heads']%c['ssm_groups']==0,'Head groups')
 if c['ffn_type']=='moe':require(integer(c['experts'],2,32) and integer(c['top_k'],1,c['experts']),'Expert geometry')
 else:require(c['experts']==0 and c['top_k']==0,'Dense expert flags')
 for name in ['rope_theta','norm_eps']:require(type(c[name]) in [int,float] and math.isfinite(c[name]) and c[name]>0,'Positive '+name)
 return c
def schedule(c):return ['S','A','S','S'] if c['mix']=='hybrid' else [('A' if c['mix']=='attention' else 'S')]*c['layers']
def source_identity():
 root=Path(__file__).resolve().parent;return digest({p:file_sha(root/p) for p in ['model.py','state_block.py','state_core.py','codec.py','common.py']})
def tensor_hash(t):return hashlib.sha256(t.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()).hexdigest()
class RMS(nn.Module):
 def __init__(self,n,eps):super().__init__();self.weight=nn.Parameter(torch.ones(n));self.eps=eps
 def forward(self,x):
  y=x.to(torch.float64 if x.dtype==torch.float64 else torch.float32);return (y*torch.rsqrt(y.square().mean(-1,keepdim=True)+self.eps)).to(x.dtype)*self.weight
class FFN(nn.Module):
 def __init__(self,h,f):super().__init__();self.gate=nn.Linear(h,f,bias=False);self.up=nn.Linear(h,f,bias=False);self.down=nn.Linear(f,h,bias=False)
 def forward(self,x):return self.down(F.silu(self.gate(x))*self.up(x))
class FeedForward(nn.Module):
 def __init__(self,c):
  super().__init__();self.c=c;self.shared=FFN(c['hidden'],c['ffn'])
  if c['ffn_type']=='moe':self.router=nn.Linear(c['hidden'],c['experts'],bias=False);self.experts=nn.ModuleList([FFN(c['hidden'],c['ffn']) for _ in range(c['experts'])])
 def forward(self,x,mask):
  flat=x.reshape(-1,x.shape[-1]);idx=mask.reshape(-1).nonzero().flatten();v=flat[idx];n=len(idx);out=torch.zeros_like(flat);counts=[];aux=x.sum()*0
  if not n:return out.reshape_as(x),aux,{'valid_rows':0,'shared_rows':0,'routed_rows':0,'expert_rows':[0]*self.c['experts']}
  value=self.shared(v)
  if self.c['ffn_type']=='moe':
   probs=self.router(v).float().softmax(-1);selected=probs.argsort(dim=-1,descending=True,stable=True)[:,:self.c['top_k']];chosen=probs.gather(1,selected);weights=chosen/chosen.sum(-1,keepdim=True);routed=torch.zeros_like(value)
   for i,expert in enumerate(self.experts):
    row,slot=(selected==i).nonzero(as_tuple=True);counts.append(len(row))
    if len(row):routed.index_add_(0,row,expert(v[row])*weights[row,slot,None].to(value.dtype))
   value=value+routed;frequency=torch.tensor(counts,device=x.device,dtype=probs.dtype)/(n*self.c['top_k']);aux=self.c['experts']*(frequency.detach()*probs.mean(0)).sum()
  out.index_copy_(0,idx,value.to(out.dtype));return out.reshape_as(x),aux,{'valid_rows':n,'shared_rows':n,'routed_rows':sum(counts),'expert_rows':counts}
def positions(mask,reset,start=0,segment=0):
 b,t=mask.shape;counts=torch.full((b,),start,dtype=torch.long,device=mask.device);segments=torch.full_like(counts,segment);ps=[];ds=[]
 for i in range(t):
  counts=torch.where(reset[:,i],torch.zeros_like(counts),counts);segments=segments+reset[:,i].long();ps.append(counts.clone());ds.append(segments.clone());counts=counts+mask[:,i].long()
 return torch.stack(ps,1),torch.stack(ds,1),counts,segments
def rotate(x,pos,theta):
 d=x.shape[-1];work=torch.float64 if x.dtype==torch.float64 else torch.float32;inv=theta**(-torch.arange(0,d,2,dtype=work,device=x.device)/d);a=pos.to(work)[...,None]*inv;a=torch.cat([a,a],-1)[:,None];half=torch.cat([-x[...,d//2:],x[...,:d//2]],-1);return x*a.cos().to(x.dtype)+half*a.sin().to(x.dtype)
class Attention(nn.Module):
 def __init__(self,c):
  super().__init__();self.c=c;h=c['hidden'];d=c['head_dim'];self.q=nn.Linear(h,c['q_heads']*d,bias=False);self.k=nn.Linear(h,c['kv_heads']*d,bias=False);self.v=nn.Linear(h,c['kv_heads']*d,bias=False);self.o=nn.Linear(c['q_heads']*d,h,bias=False)
 def forward(self,x,mask,pos,segments,past=None):
  b,t,h=x.shape;c=self.c;d=c['head_dim'];q=rotate(self.q(x).reshape(b,t,c['q_heads'],d).transpose(1,2),pos,c['rope_theta']);k=rotate(self.k(x).reshape(b,t,c['kv_heads'],d).transpose(1,2),pos,c['rope_theta']);v=self.v(x).reshape(b,t,c['kv_heads'],d).transpose(1,2);kp=pos;kd=segments;km=mask
  if past is not None:
   k=torch.cat([past['k'],k],2);v=torch.cat([past['v'],v],2);n=past['k'].shape[2];kp=torch.cat([torch.arange(n,device=x.device)[None],pos],1);kd=torch.cat([torch.full((1,n),past['segment'],device=x.device,dtype=torch.long),segments],1);km=torch.cat([torch.ones(1,n,dtype=torch.bool,device=x.device),mask],1)
  allowed=(kp[:,None,:]<=pos[:,:,None])&(kd[:,None,:]==segments[:,:,None])&km[:,None,:];repeat=c['q_heads']//c['kv_heads'];kk=k.repeat_interleave(repeat,1);vv=v.repeat_interleave(repeat,1);score=(q@kk.transpose(-1,-2))/math.sqrt(d);score=score.masked_fill(~allowed[:,None],torch.finfo(score.dtype).min);w=score.float().softmax(-1).to(vv.dtype);value=(w@vv).transpose(1,2).reshape(b,t,-1);out=self.o(value)*mask[...,None]
  # Cache only the last independent sample, never keys from a closed sample.
  saved=None
  if b==1:
   choose=km[0]&(kd[0]==segments[0,-1]);saved={'k':k[:,:,choose].contiguous(),'v':v[:,:,choose].contiguous(),'segment':int(segments[0,-1])}
  return out,saved
class Block(nn.Module):
 def __init__(self,c,kind):
  super().__init__();self.kind=kind;self.norm1=RMS(c['hidden'],c['norm_eps']);self.norm2=RMS(c['hidden'],c['norm_eps']);self.ff=FeedForward(c)
  self.mixer=Attention(c) if kind=='A' else StateBlock(c['hidden'],c['ssm_heads'],c['ssm_head_dim'],c['state_dim'],c['ssm_groups'],c['conv_width'],c['norm_eps'])
 def forward(self,x,mask,reset,pos,segments,past=None,algorithm='recurrent',chunk_size=16):
  z=self.norm1(x)
  mixed,state=self.mixer(z,mask,pos,segments,past) if self.kind=='A' else self.mixer(z,mask,reset,past,algorithm,chunk_size)
  x=(x+mixed)*mask[...,None];ff,aux,stats=self.ff(self.norm2(x),mask);return (x+ff)*mask[...,None],aux,stats,state
def cache_digest(cache):
 meta={k:v for k,v in cache.items() if k not in ['layers','cache_sha256']};layers=[]
 for layer in cache['layers']:layers.append({k:tensor_hash(v) if isinstance(v,torch.Tensor) else v for k,v in layer.items()})
 return digest(meta|{'layers':layers})
def cache_metrics(cache):
 tensors=[t for layer in cache['layers'] for t in layer.values() if isinstance(t,torch.Tensor)];stores={t.untyped_storage().data_ptr():t.untyped_storage().nbytes() for t in tensors if t.numel()};return {'logical_bytes':sum(t.numel()*t.element_size() for t in tensors),'unique_storage_bytes':sum(stores.values()),'unique_storages':len(stores),'tensor_count':len(tensors),'nonempty_tensor_count':sum(t.numel()>0 for t in tensors)}
def validate_cache(cache,model,request_id,document_id):
 c=model.config;fields={'kind','config_sha256','model_sha256','codec_sha256','source_sha256','request_id','document_id','length','segment','cursor','layers','cache_sha256'}
 require(isinstance(cache,dict) and set(cache)==fields,'Cache fields');require(cache['kind']=='hybrid-cache147-v1' and cache['config_sha256']==digest(c) and cache['model_sha256']==model.identity() and cache['codec_sha256']==codec.IDENTITY and cache['source_sha256']==source_identity(),'Cache computation identity');require(cache['request_id']==request_id and cache['document_id']==document_id,'Cache owner/document')
 require(integer(cache['length'],0,c['context']) and integer(cache['segment'],0) and integer(cache['cursor'],cache['length']) and isinstance(cache['layers'],list) and len(cache['layers'])==c['layers'],'Cache position/layers')
 dtype=next(model.parameters()).dtype;device=next(model.parameters()).device;state_dtype=torch.float64 if dtype==torch.float64 else torch.float32
 for kind,layer in zip(schedule(c),cache['layers']):
  require(isinstance(layer,dict) and set(layer)==({'k','v','segment'} if kind=='A' else {'conv','ssm'}),'Cache layer fields')
  shapes={'k':(1,c['kv_heads'],cache['length'],c['head_dim']),'v':(1,c['kv_heads'],cache['length'],c['head_dim'])} if kind=='A' else {'conv':(1,c['ssm_heads']*c['ssm_head_dim']+2*c['ssm_groups']*c['state_dim'],c['conv_width']),'ssm':(1,c['ssm_heads'],c['ssm_head_dim'],c['state_dim'])}
  if kind=='A':require(layer['segment']==cache['segment'],'Cache segment')
  for name,shape in shapes.items():
   t=layer[name];require(isinstance(t,torch.Tensor) and tuple(t.shape)==shape and t.dtype==(state_dtype if name=='ssm' else dtype) and t.device==device and t.is_contiguous() and bool(torch.isfinite(t).all()) and t.untyped_storage().nbytes()==t.numel()*t.element_size(),'Cache tensor '+name)
 metrics=cache_metrics(cache);require(metrics['unique_storages']==metrics['nonempty_tensor_count'],'Aliased cache storage');require(cache_digest(cache)==cache['cache_sha256'],'Cache integrity')
class Model(nn.Module):
 def __init__(self,config=None):
  super().__init__();self.config=validate_config(DEFAULT if config is None else config);c=self.config;self.embedding=nn.Embedding(c['vocab'],c['hidden']);self.blocks=nn.ModuleList([Block(c,k) for k in schedule(c)]);self.final_norm=RMS(c['hidden'],c['norm_eps'])
  for module in self.modules():
   if isinstance(module,(nn.Linear,nn.Embedding)):nn.init.normal_(module.weight,std=.02)
 def identity(self):return digest({'config':self.config,'tensors':{name:tensor_hash(t) for name,t in self.state_dict().items()}})
 def forward(self,ids,mask=None,reset=None,cache=None,use_cache=False,request_id=None,document_id=None,algorithm='recurrent',chunk_size=16):
  c=self.config;require(isinstance(ids,torch.Tensor) and ids.dtype==torch.long and ids.ndim==2 and ids.shape[0]>0 and 0<ids.shape[1]<=c['context'] and bool(((ids>=0)&(ids<c['vocab'])).all()),'Token IDs');mask=ids.ne(codec.PAD) if mask is None else mask;reset=torch.zeros_like(mask) if reset is None else reset;require(mask.dtype==reset.dtype==torch.bool and mask.shape==reset.shape==ids.shape and mask.device==reset.device==ids.device and not bool((reset&~mask).any()),'Mask/reset')
  start=segment=cursor=0
  if cache is not None or use_cache:
   require(not self.training and ids.shape[0]==1 and isinstance(request_id,str) and request_id and isinstance(document_id,str) and document_id,'Cached inference owner')
   # Cache interchange currently fixes activation dtype to weight dtype;
   # mixed-precision cache policy is tested at StateBlock, not asserted here.
   require(not torch.is_autocast_enabled('cpu') and not torch.is_autocast_enabled('cuda'),'Autocast full-model cache unsupported')
   if cache is not None:validate_cache(cache,self,request_id,document_id);start=cache['length'];segment=cache['segment'];cursor=cache['cursor']
  pos,segments,counts,last_segments=positions(mask,reset,start,segment);require(not bool(((pos>=c['context'])&mask).any()),'Per-sample context overflow');x=self.embedding(ids)*mask[...,None];aux=[];stats=[];states=[]
  for i,block in enumerate(self.blocks):
   x,loss,stat,state=block(x,mask,reset,pos,segments,None if cache is None else cache['layers'][i],algorithm,chunk_size);aux.append(loss);stats.append(stat);states.append(state)
  logits=F.linear(self.final_norm(x),self.embedding.weight)*mask[...,None];result={'logits':logits,'aux':torch.stack(aux).mean(),'routing':stats}
  if use_cache:
   states=[{k:v.contiguous().clone() if isinstance(v,torch.Tensor) else v for k,v in state.items()} for state in states]
   value={'kind':'hybrid-cache147-v1','config_sha256':digest(c),'model_sha256':self.identity(),'codec_sha256':codec.IDENTITY,'source_sha256':source_identity(),'request_id':request_id,'document_id':document_id,'length':int(counts[0]),'segment':int(last_segments[0]),'cursor':cursor+ids.shape[1],'layers':states};value['cache_sha256']=cache_digest(value);result['cache']=value
  return result
 def parameter_count(self):
  c=self.config;h=c['hidden'];ff=3*h*c['ffn']*(c['experts']+1 if c['ffn_type']=='moe' else 1)+h*c['experts'];n=c['vocab']*h+h
  for block in self.blocks:n+=2*h+ff+(block.mixer.parameter_count() if block.kind=='S' else h*(2*c['q_heads']+2*c['kv_heads'])*c['head_dim'])
  return n
 def optimizer_groups(self,weight_decay):
  decay=[];no=[]
  for name,p in self.named_parameters():(no if name.endswith(('A_log','dt_bias','.D','norm_weight','conv_bias')) or 'norm' in name else decay).append(p)
  return [{'params':decay,'weight_decay':weight_decay},{'params':no,'weight_decay':0.}]
def collate(rows,device='cpu',context=512):
 require(rows,'Empty batch');items=[codec.supervised(r['prompt'],r['mode'],r['answer'],r['certificate'],r['teacher_mode'],context) for r in rows];n=max(len(r['x']) for r in items);x=torch.full((len(rows),n),codec.PAD,dtype=torch.long,device=device);y=torch.full_like(x,-100);mask=torch.zeros_like(x,dtype=torch.bool);answer_mask=torch.zeros_like(mask)
 for i,r in enumerate(items):m=len(r['x']);x[i,:m]=torch.tensor(r['x'],device=device);y[i,:m]=torch.tensor(r['y'],device=device);mask[i,:m]=True;answer_mask[i,:m]=torch.tensor(r['answer_mask'],device=device)
 return x,y,mask,answer_mask
def loss_parts(result,labels,answer_mask,aux_weight=.01):
 require(type(aux_weight) in [float,int] and math.isfinite(aux_weight) and aux_weight>=0,'Aux weight');require(labels.dtype==torch.long and labels.shape==result['logits'].shape[:2] and answer_mask.dtype==torch.bool and answer_mask.shape==labels.shape,'Loss shapes');valid=labels.ne(-100);count=valid.sum(-1);acount=answer_mask.sum(-1);require(bool((count>0).all()) and bool((acount>0).all()) and bool((~answer_mask|valid).all()),'Zero/misaligned targets');raw=F.cross_entropy(result['logits'].float().reshape(-1,codec.VOCAB),labels.reshape(-1),ignore_index=-100,reduction='none').view_as(labels);ce=(raw.sum(-1)/count).mean();ace=((raw*answer_mask).sum(-1)/acount).mean();return ce+aux_weight*result['aux'],ce,ace,{'samples':len(labels),'targets':int(count.sum()),'answer_targets':int(acount.sum())}
