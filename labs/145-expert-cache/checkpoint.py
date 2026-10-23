"""Self-identifying tensor payloads. Only this lab's own checkpoints are accepted."""
from pathlib import Path
import hashlib,math,random
import numpy as np
import torch
from common import require,canonical,digest,integer
import codec
def source_identity():
 root=Path(__file__).resolve().parent;h=hashlib.sha256()
 for name in ['common.py','codec.py','dataset.py','routing.py','model.py','checkpoint.py','training.py']:
  h.update(name.encode());h.update((root/name).read_bytes())
 return h.hexdigest()
def tree_identity(x):
 if isinstance(x,torch.Tensor):return {'tensor':str(x.dtype),'shape':list(x.shape),'sha256':hashlib.sha256(x.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()).hexdigest()}
 if isinstance(x,dict):
  require(all(type(k) in [str,int] for k in x),'Checkpoint key type');return {'dict':[[tree_identity(k),tree_identity(v)] for k,v in sorted(x.items(),key=lambda p:(type(p[0]).__name__,repr(p[0])))]}
 if isinstance(x,(tuple,list)):return {'tuple' if isinstance(x,tuple) else 'list':[tree_identity(v) for v in x]}
 require(x is None or type(x) in [str,bool,int,float],'Unsupported checkpoint value');require(not isinstance(x,float) or math.isfinite(x),'Nonfinite checkpoint scalar');return x
def payload_digest(x):return digest(tree_identity(x))
def cpu_tree(x):
 if isinstance(x,torch.Tensor):return x.detach().cpu().clone()
 if isinstance(x,dict):return {k:cpu_tree(v) for k,v in x.items()}
 if isinstance(x,tuple):return tuple(cpu_tree(v) for v in x)
 if isinstance(x,list):return [cpu_tree(v) for v in x]
 return x
def rng_state():
 n=np.random.get_state();return {'python':random.getstate(),'numpy':[n[0],n[1].tolist(),int(n[2]),int(n[3]),float(n[4])],'torch':torch.get_rng_state(),'cuda':torch.cuda.get_rng_state_all() if torch.cuda.is_available() else []}
def restore_rng(x):
 require(isinstance(x,dict) and set(x)=={'python','numpy','torch','cuda'},'RNG fields');random.setstate(x['python']);n=x['numpy'];np.random.set_state((n[0],np.array(n[1],dtype=np.uint32),n[2],n[3],n[4]));torch.set_rng_state(x['torch'])
 if x['cuda']:require(torch.cuda.is_available(),'CUDA RNG unavailable');torch.cuda.set_rng_state_all(x['cuda'])
def save(path,payload):
 path=Path(path);require(not path.exists(),'Checkpoint already exists');temporary=path.with_name('.'+path.name+'.tmp');require(not temporary.exists(),'Partial checkpoint exists');x=cpu_tree(payload);x['payload_sha256']=payload_digest(x);torch.save(x,temporary);temporary.replace(path);return x['payload_sha256']
def load(path,kind):
 x=torch.load(path,map_location='cpu',weights_only=True);require(isinstance(x,dict) and x.get('kind')==kind and 'payload_sha256' in x,'Checkpoint kind/schema');expected=x['payload_sha256'];body={k:v for k,v in x.items() if k!='payload_sha256'};require(payload_digest(body)==expected,'Checkpoint payload checksum');require(x.get('source_sha256')==source_identity() and x.get('codec_sha256')==codec.IDENTITY,'Checkpoint source/codec mismatch');return x
def restore_model(x,device='cpu'):
 from model import Model,validate_config
 require(x.get('kind')=='training145-v1','Training checkpoint required');c=validate_config(x['model_config']);m=Model(c)
 require(isinstance(x['model'],dict) and all(isinstance(v,torch.Tensor) and bool(torch.isfinite(v).all()) for v in x['model'].values()),'Model state must be finite tensors')
 m.load_state_dict(x['model'],strict=True);require(m.identity()==x['model_sha256'],'Model weight identity mismatch');return m.to(device)
