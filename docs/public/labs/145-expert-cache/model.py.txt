"""Original causal MoE and owner-normalized KV reference. No upstream model code."""
import math,hashlib,copy
import torch
from torch import nn
from common import require,integer,canonical,digest
from routing import causal_route
import codec
DEFAULT={'layers':4,'width':64,'heads':4,'kv_heads':2,'ffn':128,'experts':4,'share':2,'context':256,'window':32,'capacity':8,'mode':'recycle','route_seed':145,'vocab':codec.VOCAB}
def validate_config(c):
 require(isinstance(c,dict) and set(c)==set(DEFAULT),'Model config fields')
 for k in set(c)-{'mode'}:require(integer(c[k],0 if k in ['capacity','route_seed'] else 1,10**6),'Invalid model integer '+k)
 require(c['mode'] in ['dropless','drop','recycle'] and c['vocab']==codec.VOCAB,'Model mode/vocab')
 require(c['width']%c['heads']==0 and c['heads']%c['kv_heads']==0 and (c['width']//c['heads'])%2==0,'Attention geometry')
 require(c['layers']<=16 and c['width']<=512 and c['experts']<=32 and c['context']<=4096 and c['share']<=c['layers'] and c['layers']*(c['experts']+1)*3*c['width']*c['ffn']<=50000000,'Teaching model size bounds')
 return dict(c)
class RMS(nn.Module):
 def __init__(self,d):super().__init__();self.weight=nn.Parameter(torch.ones(d))
 def forward(self,x):return (x.float()*torch.rsqrt(x.float().square().mean(-1,keepdim=True)+1e-5)).to(x.dtype)*self.weight
def rotate(x,positions):
 d=x.shape[-1];freq=10000.**(-torch.arange(0,d,2,device=x.device,dtype=torch.float32)/d);angle=positions.float()[...,None]*freq;angle=torch.cat([angle,angle],-1)[:,None];a,b=x.chunk(2,-1);return x*angle.cos().to(x.dtype)+torch.cat([-b,a],-1)*angle.sin().to(x.dtype)
class FeedForward(nn.Module):
 def __init__(self,w,f):super().__init__();self.gate=nn.Linear(w,f,bias=False);self.up=nn.Linear(w,f,bias=False);self.down=nn.Linear(f,w,bias=False)
 def forward(self,x):return self.down(torch.nn.functional.silu(self.gate(x))*self.up(x))
class Experts(nn.Module):
 def __init__(self,c,layer):
  super().__init__();self.c=c;self.layer=layer;self.router=nn.Linear(c['width'],c['experts'],bias=False);self.shared=FeedForward(c['width'],c['ffn']);self.specialized=nn.ModuleList([FeedForward(c['width'],c['ffn']) for _ in range(c['experts'])])
 def forward(self,x,valid,keys,states):
  b,t,w=x.shape;probs=self.router(x).float().softmax(-1);preferred=probs.detach().argmax(-1).cpu().tolist();mask=valid.cpu().tolist();assigned=[];next_states=[];traces=[]
  for i in range(b):
   a,s,tr=causal_route(preferred[i],mask[i],self.c['experts'],self.c['window'],self.c['capacity'],self.c['mode'],self.c['route_seed'],str(self.layer)+'|'+keys[i],None if states is None else states[i]);assigned.append(a);next_states.append(s);traces+=tr
  chosen=torch.tensor(assigned,device=x.device);flat=x.reshape(-1,w);fm=valid.reshape(-1);out=torch.zeros_like(flat);good=fm.nonzero().flatten()
  if len(good):out.index_add_(0,good,self.shared(flat[good]))
  weights=probs.gather(-1,chosen.clamp_min(0).unsqueeze(-1)).squeeze(-1);rows=0
  for e,expert in enumerate(self.specialized):
   indices=((chosen.reshape(-1)==e)&fm).nonzero().flatten();rows+=len(indices)
   if len(indices):out.index_add_(0,indices,expert(flat[indices])*weights.reshape(-1)[indices,None].to(x.dtype))
  if len(good):
   p=probs.reshape(-1,self.c['experts'])[good];f=torch.nn.functional.one_hot(p.detach().argmax(-1),self.c['experts']).float().mean(0);aux=self.c['experts']*(f*p.mean(0)).sum()
  else:aux=probs.sum()*0
  metrics={'valid':len(good),'shared_rows':len(good),'specialist_rows':rows,'dropped':sum(r['chosen']<0 for r in traces),'reassigned':sum(r['reassigned'] for r in traces)}
  return out.reshape(b,t,w),aux,next_states,metrics
class KVSource(nn.Module):
 def __init__(self,c):
  super().__init__();self.h=c['kv_heads'];self.d=c['width']//c['heads'];self.k=nn.Linear(c['width'],self.h*self.d,bias=False);self.v=nn.Linear(c['width'],self.h*self.d,bias=False);self.key_norm=RMS(self.d)
 def forward(self,x,pos):
  b,t,_=x.shape;k=self.k(x).view(b,t,self.h,self.d).transpose(1,2);v=self.v(x).view(b,t,self.h,self.d).transpose(1,2);return rotate(self.key_norm(k),pos),v
class Layer(nn.Module):
 def __init__(self,c,i):
  super().__init__();self.norm=RMS(c['width']);self.post=RMS(c['width']);self.q=nn.Linear(c['width'],c['width'],bias=False);self.qnorm=RMS(c['width']//c['heads']);self.proj=nn.Linear(c['width'],c['width'],bias=False);self.experts=Experts(c,i)
class Model(nn.Module):
 def __init__(self,c=None):
  super().__init__();self.config=validate_config(DEFAULT if c is None else c);c=self.config;self.embed=nn.Embedding(c['vocab'],c['width'],padding_idx=codec.PAD);self.layers=nn.ModuleList([Layer(c,i) for i in range(c['layers'])]);self.sources=nn.ModuleDict({str(i):KVSource(c) for i in range(0,c['layers'],c['share'])});self.norm=RMS(c['width']);self.head=nn.Linear(c['width'],c['vocab'],bias=False);self.head.weight=self.embed.weight
  for m in self.modules():
   if isinstance(m,(nn.Linear,nn.Embedding)):nn.init.normal_(m.weight,std=.02)
  with torch.no_grad():self.embed.weight[codec.PAD].zero_()
 def identity(self):
  h=hashlib.sha256(canonical(self.config))
  for name,tensor in self.state_dict().items():h.update(name.encode());h.update(str(tensor.dtype).encode());h.update(tensor.detach().cpu().contiguous().view(torch.uint8).numpy().tobytes())
  return h.hexdigest()
 def forward(self,tokens,valid=None,route_keys=None,cache=None,use_cache=False,storage='shared'):
  c=self.config;require(tokens.ndim==2 and tokens.dtype==torch.long and tokens.numel()>0,'Tokens require nonempty int64 [B,T]');b,t=tokens.shape;require(bool(((tokens>=0)&(tokens<c['vocab'])).all()),'Token id range');valid=tokens.ne(codec.PAD) if valid is None else valid;require(valid.shape==tokens.shape and valid.dtype==torch.bool,'Valid mask shape/dtype')
  keys=[f'row{i}' for i in range(b)] if route_keys is None else list(route_keys);require(len(keys)==b and all(isinstance(x,str) and 0<len(x)<200 for x in keys) and len(set(keys))==b,'Routing keys')
  require(cache is None or use_cache,'Past cache requires use_cache');require(not use_cache or not self.training,'Cache is inference-only')
  if cache is not None:validate_cache(cache,self,keys,storage)
  previous=0 if cache is None else cache['length'];require(previous+t<=c['context'],'Context limit; no silent truncation')
  old_mask=torch.zeros(b,0,dtype=torch.bool,device=tokens.device) if cache is None else cache['valid'].to(tokens.device);whole=torch.cat([old_mask,valid],1);positions=old_mask.long().sum(1)[:,None]+valid.long().cumsum(1)-1;positions=positions.clamp_min(0)
  new_cache={'schema':'owner-cache-v1','config_sha256':digest(c),'model_sha256':self.identity(),'codec_sha256':codec.IDENTITY,'storage':storage,'keys':keys,'length':previous+t,'valid':whole.detach().clone(),'kv':{},'routing':[]} if use_cache else None
  require(storage in ['shared','duplicate'],'Unknown cache storage');x=self.embed(tokens)*valid[...,None];owner_values=None;aux=[];metrics=[]
  for i,layer in enumerate(self.layers):
   normalized=layer.norm(x);owner=i-i%c['share']
   if i==owner:owner_values=self.sources[str(owner)](normalized,positions)
   k,v=owner_values;slot=owner if storage=='shared' else i
   if use_cache:
    if str(slot) not in new_cache['kv']:
     if cache is not None:
      pk,pv=cache['kv'][str(slot)];k=torch.cat([pk.to(k.device),k],2);v=torch.cat([pv.to(v.device),v],2)
     if storage=='duplicate':k,v=k.clone(),v.clone()
     new_cache['kv'][str(slot)]=(k.detach(),v.detach())
    else:k,v=new_cache['kv'][str(slot)]
   q=layer.q(normalized).view(b,t,c['heads'],c['width']//c['heads']).transpose(1,2);q=rotate(layer.qnorm(q),positions);repeat=c['heads']//c['kv_heads'];kk=k.repeat_interleave(repeat,dim=1);vv=v.repeat_interleave(repeat,dim=1)
   allowed=whole[:,None,None,:]& (torch.arange(previous+t,device=x.device)[None,None,None,:]<=torch.arange(previous,previous+t,device=x.device)[None,None,:,None]);scores=(q@kk.transpose(-2,-1)).float()/math.sqrt(q.shape[-1]);prob=scores.masked_fill(~allowed,-1e9).softmax(-1);attended=(prob.to(vv.dtype)@vv).transpose(1,2).reshape(b,t,c['width']);x=x+layer.proj(attended)*valid[...,None]
   y,loss,states,m=layer.experts(layer.post(x),valid,keys,None if cache is None else cache['routing'][i]);x=(x+y)*valid[...,None];aux.append(loss);metrics.append(m)
   if use_cache:new_cache['routing'].append(states)
  return {'logits':self.head(self.norm(x)),'aux':torch.stack(aux).mean(),'cache':new_cache,'routing':metrics}
def validate_cache(cache,model,keys,storage):
 c=model.config;require(isinstance(cache,dict) and set(cache)=={'schema','config_sha256','model_sha256','codec_sha256','storage','keys','length','valid','kv','routing'},'Cache fields')
 require(cache['schema']=='owner-cache-v1' and cache['config_sha256']==digest(c) and cache['model_sha256']==model.identity() and cache['codec_sha256']==codec.IDENTITY,'Cache identity mismatch');require(cache['storage']==storage and cache['keys']==keys,'Cache policy/request mismatch');n=cache['length'];b=len(keys);require(integer(n,1,c['context']) and isinstance(cache['valid'],torch.Tensor) and cache['valid'].dtype==torch.bool and tuple(cache['valid'].shape)==(b,n),'Cache position/mask')
 expected={str(i) for i in (range(0,c['layers'],c['share']) if storage=='shared' else range(c['layers']))};require(isinstance(cache['kv'],dict) and set(cache['kv'])==expected,'Cache owners')
 for pair in cache['kv'].values():
  require(isinstance(pair,(list,tuple)) and len(pair)==2,'Cache KV pair')
  for v in pair:require(isinstance(v,torch.Tensor) and v.dtype==model.embed.weight.dtype and tuple(v.shape)==(b,c['kv_heads'],n,c['width']//c['heads']) and bool(torch.isfinite(v).all()),'Cache KV tensor')
 require(isinstance(cache['routing'],list) and len(cache['routing'])==c['layers'],'Routing layer count')
 for states in cache['routing']:
  require(isinstance(states,list) and len(states)==b,'Routing batch state')
  for j,s in enumerate(states):
   require(isinstance(s,dict) and set(s)=={'seen','loads'} and integer(s['seen']) and s['seen']==int(cache['valid'][j].sum()),'Routing cursor');require(isinstance(s['loads'],list) and len(s['loads'])==c['experts'] and all(integer(v) for v in s['loads']),'Routing loads');used=(s['seen']-1)%c['window']+1 if s['seen'] else 0;require(sum(s['loads'])<=used,'Routing load total')
   if c['mode']=='dropless':require(sum(s['loads'])==used,'Dropless missing load')
   else:require(all(v<=c['capacity'] for v in s['loads']),'Routing capacity')
def cache_metrics(cache):
 tensors=[t for pair in cache['kv'].values() for t in pair];storages={t.untyped_storage().data_ptr():t.untyped_storage().nbytes() for t in tensors};return {'tensor_bytes':sum(t.numel()*t.element_size() for t in tensors),'unique_storage_bytes':sum(storages.values()),'unique_storages':len(storages),'length':cache['length']}
def collate(rows,device,context=256):
 prepared=[codec.supervised(r['prompt'],r['answer'],context) for r in rows];require(prepared,'Empty batch');length=max(len(x['x']) for x in prepared);x=torch.zeros(len(rows),length,dtype=torch.long,device=device);y=torch.full_like(x,-100)
 for i,r in enumerate(prepared):x[i,:len(r['x'])]=torch.tensor(r['x'],device=device);y[i,:len(r['y'])]=torch.tensor(r['y'],device=device)
 return x,y,x.ne(codec.PAD)
def loss_parts(out,y,coefficient):
 require(type(coefficient) in [int,float] and math.isfinite(coefficient) and coefficient>=0,'Aux coefficient');count=int(y.ne(-100).sum());require(count>0,'Zero target batch');ce=torch.nn.functional.cross_entropy(out['logits'].float().reshape(-1,codec.VOCAB),y.reshape(-1),ignore_index=-100,reduction='sum')/count;return ce+coefficient*out['aux'],ce,count
