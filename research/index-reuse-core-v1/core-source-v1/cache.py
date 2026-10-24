"""Owned, immutable snapshots for this teaching model, not an HF cache API."""
from pathlib import Path
import hashlib,copy
import torch
from common import canonical,digest,require,integer
def tensor_sha(t):
 require(isinstance(t,torch.Tensor),'Tensor');data=t.detach().contiguous().cpu().view(torch.uint8).numpy().tobytes();return hashlib.sha256(canonical([str(t.dtype),list(t.shape)]).encode()+data).hexdigest()
def model_sha(model):return digest([(n,tensor_sha(t)) for n,t in sorted(model.state_dict().items())])
def source_sha():return digest({n:hashlib.sha256((Path(__file__).parent/n).read_bytes()).hexdigest() for n in ['model.py','cache.py','codec.py','common.py']})
def payload_sha(state):
 def convert(x):
  if isinstance(x,torch.Tensor):return {'tensor':tensor_sha(x)}
  if isinstance(x,dict):return {k:convert(v) for k,v in x.items() if k!='sha256'}
  if isinstance(x,(list,tuple)):return [convert(v) for v in x]
  return x
 return digest(convert(state))
def make(model,request,ids,valid,docs,positions,layers,last_logits,dense):
 def detached(x):
  if isinstance(x,torch.Tensor):return x.detach().clone()
  if isinstance(x,dict):return {k:detached(v) for k,v in x.items()}
  if isinstance(x,list):return [detached(v) for v in x]
  return x
 state={'schema':'index-reuse-kv149-v1','request':request,'config':model.config_identity,'weights':model_sha(model),'source':source_sha(),'dense':dense,'ids':ids,'valid':valid,'docs':docs,'positions':positions,'layers':layers,'last_logits':last_logits};state=detached(state);state['sha256']=payload_sha(state);return state
def clone(state):return copy.deepcopy(state)
def validate(model,state,request,batch,dense):
 fields={'schema','request','config','weights','source','dense','ids','valid','docs','positions','layers','last_logits','sha256'}
 require(type(state) is dict and set(state)==fields,'Cache fields');require(state['schema']=='index-reuse-kv149-v1' and state['request']==request and type(state['dense']) is bool and state['dense']==dense,'Cache owner/mode');require(state['config']==model.config_identity and state['weights']==model_sha(model) and state['source']==source_sha(),'Cache model/source changed')
 c=model.cfg;device=model.embedding.weight.device;dtype=model.embedding.weight.dtype
 valid=state['valid'];require(isinstance(valid,torch.Tensor) and valid.dtype==torch.bool and valid.ndim==2 and valid.shape[0]==batch and valid.shape[1]<=c.context,'Cache valid shape');n=valid.shape[1]
 for key in ['ids','docs','positions']:
  t=state[key];require(isinstance(t,torch.Tensor) and t.dtype==torch.long and t.shape==valid.shape,'Cache integer layout')
 require(all(state[k].device==device for k in ['ids','docs','positions','valid']),'Cache layout device');require(bool((state['ids'][~valid]==model.pad_id).all()) and bool(((state['ids'][valid]>=0)&(state['ids'][valid]<c.vocab)&(state['ids'][valid]!=model.pad_id)).all()),'Cache tokens')
 expected=model.layout(valid,state['docs']);require(torch.equal(expected,state['positions']),'Cache positions');require(type(state['layers']) is list and len(state['layers'])==c.layers,'Cache layers');width=n if dense else min(c.top_k,n);donor=None
 def tensor(t,shape):require(isinstance(t,torch.Tensor) and t.shape==shape and t.dtype==dtype and t.device==device and not t.requires_grad and bool(torch.isfinite(t).all()),'Cache tensor shape/dtype/finite')
 for i,layer in enumerate(state['layers']):
  require(type(layer) is dict and set(layer)=={'latent','rotary','index','selected'},'Cache layer fields');tensor(layer['latent'],(batch,n,c.kv_rank));tensor(layer['rotary'],(batch,n,c.rope_dim))
  if c.indexer_types[i]=='F':tensor(layer['index'],(batch,n,c.index_dim));donor=i
  else:require(layer['index'] is None and donor is not None,'Shared cache donor')
  chosen=layer['selected'];require(isinstance(chosen,torch.Tensor) and chosen.shape==(batch,width) and chosen.dtype==torch.long and chosen.device==device and not chosen.requires_grad,'Cache selected shape');require(bool(((chosen>=-1)&(chosen<n)).all()),'Cache selected bounds')
  if n:
   for b in range(batch):
    ids=chosen[b][chosen[b]>=0];require(ids.numel()==ids.unique().numel(),'Cache duplicate selected');expected_count=int((valid[b]&(state['docs'][b]==state['docs'][b,-1])).sum()) if valid[b,-1] else 0;require(ids.numel()==(expected_count if dense else min(c.top_k,expected_count)),'Cache selected count')
    require(not ids.numel() or bool((valid[b,ids]&(state['docs'][b,ids]==state['docs'][b,-1])).all()),'Cache selected document')
  if c.indexer_types[i]=='S':require(torch.equal(chosen,state['layers'][donor]['selected']),'Cache shared indices')
 tensor(state['last_logits'],(batch,c.vocab));require(state['sha256']==payload_sha(state),'Cache checksum')
