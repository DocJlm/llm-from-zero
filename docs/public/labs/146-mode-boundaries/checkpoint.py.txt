"""Own tensor checkpoints, hashed identities and explicit recovery contracts; from Lab145."""
from pathlib import Path
import hashlib,math,random
import numpy as np
import torch
from common import require,digest,integer
import codec
SOURCES=['common.py','codec.py','dataset.py','oracle.py','model.py','checkpoint.py','training.py','generation.py','scoring.py']
def source_identity():
 root=Path(__file__).resolve().parent;h=hashlib.sha256()
 for name in SOURCES:h.update(name.encode());h.update((root/name).read_bytes())
 return h.hexdigest()
def tree_identity(x):
 if isinstance(x,torch.Tensor):return {'tensor':str(x.dtype),'shape':list(x.shape),'sha256':hashlib.sha256(x.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()).hexdigest()}
 if isinstance(x,dict):
  require(all(type(k) in [str,int] for k in x),'Checkpoint key type');return {'dict':[[tree_identity(k),tree_identity(v)] for k,v in sorted(x.items(),key=lambda p:(type(p[0]).__name__,repr(p[0])))]}
 if isinstance(x,(tuple,list)):return {'tuple' if isinstance(x,tuple) else 'list':[tree_identity(v) for v in x]}
 require(x is None or type(x) in [str,bool,int,float],'Checkpoint value type');require(type(x) is not float or math.isfinite(x),'Nonfinite checkpoint value');return x
def payload_digest(x):return digest(tree_identity(x))
def cpu_tree(x):
 if isinstance(x,torch.Tensor):return x.detach().cpu().clone()
 if isinstance(x,dict):return {k:cpu_tree(v) for k,v in x.items()}
 if isinstance(x,tuple):return tuple(cpu_tree(v) for v in x)
 if isinstance(x,list):return [cpu_tree(v) for v in x]
 return x
def rng_state():
 n=np.random.get_state();return {'python':random.getstate(),'numpy':[n[0],n[1].tolist(),int(n[2]),int(n[3]),float(n[4])],'torch':torch.get_rng_state(),'cuda':torch.cuda.get_rng_state_all() if torch.cuda.is_available() else []}
def validate_rng(x):
 require(isinstance(x,dict) and set(x)=={'python','numpy','torch','cuda'},'RNG fields');require(isinstance(x['torch'],torch.Tensor) and x['torch'].dtype==torch.uint8 and x['torch'].shape==torch.Generator().get_state().shape,'Torch RNG');require(isinstance(x['python'],tuple) and len(x['python'])==3,'Python RNG');require(isinstance(x['numpy'],list) and len(x['numpy'])==5 and x['numpy'][0]=='MT19937' and len(x['numpy'][1])==624 and all(integer(v,0,2**32-1) for v in x['numpy'][1]) and integer(x['numpy'][2],0,624),'NumPy RNG');require(isinstance(x['cuda'],list) and all(isinstance(v,torch.Tensor) and v.dtype==torch.uint8 for v in x['cuda']),'CUDA RNG')
def restore_rng(x):
 validate_rng(x);random.setstate(x['python']);n=x['numpy'];np.random.set_state((n[0],np.array(n[1],dtype=np.uint32),n[2],n[3],n[4]));torch.set_rng_state(x['torch'])
 if x['cuda']:require(torch.cuda.is_available(),'CUDA RNG unavailable');torch.cuda.set_rng_state_all(x['cuda'])
def save(path,payload):
 path=Path(path);require(not path.exists(),'Checkpoint already exists');temporary=path.with_name('.'+path.name+'.tmp');require(not temporary.exists(),'Partial checkpoint exists');x=cpu_tree(payload);x['payload_sha256']=payload_digest(x);torch.save(x,temporary);temporary.replace(path);return x['payload_sha256']
def load(path,kind):
 x=torch.load(path,map_location='cpu',weights_only=True);require(isinstance(x,dict) and x.get('kind')==kind and 'payload_sha256' in x,'Checkpoint kind');body={k:v for k,v in x.items() if k!='payload_sha256'};require(payload_digest(body)==x['payload_sha256'],'Payload checksum');require(x.get('source_sha256')==source_identity() and x.get('codec_sha256')==codec.IDENTITY,'Source/codec mismatch');return x
def validate_training(x):
 from model import validate_config
 expected={'kind','source_sha256','codec_sha256','dataset_sha256','model_config','model','model_sha256','optimizer','step','cursor','pair_cursor','settings','schedule','rng','world_size','payload_sha256'};require(set(x)==expected and x['kind']=='training146-v1','Training fields');validate_config(x['model_config']);s=x['settings'];require(isinstance(s,dict) and set(s)=={'updates','batch','seed','lr','aux','device','precision','validate_every','validation_limit','save_every','threads','schedule'},'Training settings');require(integer(s['updates'],1,100000) and integer(s['batch'],2,128) and s['batch']%2==0 and integer(s['seed'],0,2**31-1),'Training schedule bounds');require(integer(x['step'],0,s['updates']) and integer(x['cursor']) and integer(x['pair_cursor']) and x['cursor']==x['step']*s['batch'] and x['pair_cursor']==x['cursor']//2 and type(x['world_size']) is int and x['world_size']==1,'Training cursors/world size');require(digest(x['schedule'])==digest({'kind':'constant-v1','step':x['step'],'total_updates':s['updates'],'base_lr':s['lr']}),'Scheduler contract');validate_rng(x['rng'])
 require(s['schedule']=='constant-v1' and integer(s['threads'],1,32) and integer(s['validate_every'],1) and integer(s['save_every'],1) and integer(s['validation_limit'],0,100000) and s['validation_limit']%2==0,'Training intervals');require(s['device'] in ['cpu','cuda'] and s['precision'] in ['fp32','bf16'] and (s['device']=='cuda' or s['precision']=='fp32'),'Training precision');require(type(s['lr']) in [int,float] and math.isfinite(s['lr']) and s['lr']>0 and type(s['aux']) in [int,float] and math.isfinite(s['aux']) and s['aux']>=0,'Training rate values')
 require(isinstance(x['model'],dict) and all(isinstance(v,torch.Tensor) and bool(torch.isfinite(v).all()) for v in x['model'].values()),'Finite model tensors');require(isinstance(x['optimizer'],dict) and set(x['optimizer'])=={'state','param_groups'},'Optimizer state')
 for v in x['optimizer']['state'].values():
  require(isinstance(v,dict),'Optimizer entry')
  for t in v.values():
   if isinstance(t,torch.Tensor):require(bool(torch.isfinite(t).all()),'Optimizer nonfinite')
def restore_model(x,device='cpu'):
 from model import Model
 validate_training(x);m=Model(x['model_config']);m.load_state_dict(x['model'],strict=True);require(m.identity()==x['model_sha256'],'Model identity');return m.to(device)
