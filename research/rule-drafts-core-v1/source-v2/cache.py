"""Owned, validated CPU/reference KV snapshots; not a serving-engine scheduler."""
import hashlib,copy
from pathlib import Path
import torch
from common import canonical,digest,require,integer,file_sha
def tensor_sha(t):
 require(isinstance(t,torch.Tensor),'Tensor');raw=t.detach().contiguous().cpu().view(torch.uint8).numpy().tobytes();return hashlib.sha256(canonical([str(t.dtype),list(t.shape)])+raw).hexdigest()
def model_sha(model):return digest([(n,tensor_sha(t)) for n,t in sorted(model.state_dict().items())])
def source_sha():return digest({n:file_sha(Path(__file__).parent/n) for n in ['model.py','cache.py','codec.py','common.py']})
def payload_sha(c):return digest({k:v for k,v in c.items() if k not in ['sha256','ids','valid','docs','positions','kv']}|{'ids':tensor_sha(c['ids']),'valid':tensor_sha(c['valid']),'docs':tensor_sha(c['docs']),'positions':tensor_sha(c['positions']),'kv':[[tensor_sha(k),tensor_sha(v)] for k,v in c['kv']]})
def make(model,kind,request,ids,valid,docs,positions,kv):
 c={'schema':'rule-drafts-kv148-v1','kind':kind,'request':request,'config':model.config_identity,'weights':model_sha(model),'source':source_sha(),'ids':ids.detach().clone(),'valid':valid.detach().clone(),'docs':docs.detach().clone(),'positions':positions.detach().clone(),'kv':[(k.detach().clone(),v.detach().clone()) for k,v in kv]};c['sha256']=payload_sha(c);return c
def validate(model,c,kind,request,batch):
 require(isinstance(c,dict) and set(c)=={'schema','kind','request','config','weights','source','ids','valid','docs','positions','kv','sha256'},'Cache fields')
 require(c['schema']=='rule-drafts-kv148-v1' and c['kind']==kind and c['request']==request,'Cache owner/kind');require(c['config']==model.config_identity and c['weights']==model_sha(model) and c['source']==source_sha(),'Cache model/source changed')
 valid,docs,pos=c['valid'],c['docs'],c['positions'];require(isinstance(valid,torch.Tensor) and valid.dtype==torch.bool and valid.ndim==2 and valid.shape[0]==batch,'Cache mask');require(isinstance(docs,torch.Tensor) and isinstance(pos,torch.Tensor) and docs.dtype==pos.dtype==torch.long and docs.shape==pos.shape==valid.shape,'Cache layout')
 require(valid.shape[1]<=model.cfg.context,'Cache context');require(torch.all(docs[~valid]==-1).item() and torch.all(pos[~valid]==0).item(),'Cache pad layout')
 require(isinstance(c['ids'],torch.Tensor) and c['ids'].dtype==torch.long and c['ids'].shape==valid.shape and torch.all(c['ids'][~valid]==0).item() and torch.all((c['ids'][valid]>0)&(c['ids'][valid]<model.cfg.vocab)).item(),'Cache token identity')
 count=model.cfg.layers if kind=='main' else 1;require(isinstance(c['kv'],list) and len(c['kv'])==count,'Cache layers');dtype=model.embedding.weight.dtype;device=model.embedding.weight.device
 require(valid.device==docs.device==pos.device==c['ids'].device==device,'Cache device')
 for pair in c['kv']:
  require(isinstance(pair,(tuple,list)) and len(pair)==2,'Cache pair')
  for t in pair:require(isinstance(t,torch.Tensor) and t.shape==(batch,model.cfg.kv_heads,valid.shape[1],model.cfg.head_dim) and t.dtype==dtype and t.device==device and not t.requires_grad and torch.isfinite(t).all().item(),'Cache KV shape/dtype/finite')
 require(c['sha256']==payload_sha(c),'Cache checksum')
def clone(c):return copy.deepcopy(c)
def crop(model,c,length):
 validate(model,c,c['kind'],c['request'],c['valid'].shape[0]);require(integer(length,0,c['valid'].shape[1]),'Cache crop length')
 out=clone(c)
 for k in ['ids','valid','docs','positions']:out[k]=out[k][:,:length].clone()
 out['kv']=[(k[:,:,:length].clone(),v[:,:,:length].clone()) for k,v in out['kv']];out['sha256']=payload_sha(out);return out
