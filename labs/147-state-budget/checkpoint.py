"""Own tensor payloads, runtime/source identity and explicit recovery validation.

Adapted from this book's Labs145/146. Loads use weights_only=True; local .pt
files are excluded from Git/package, with hashes and reproducible CLI recipes.
"""
from pathlib import Path
import hashlib,math,random,sys,re
import numpy as np
import torch
from common import require,digest,integer
import codec
SOURCES=['common.py','codec.py','dataset.py','oracle.py','state_core.py','state_block.py','model.py','checkpoint.py','training.py','generation.py','sampling.py','scoring.py','resources.py']
def source_identity():
 root=Path(__file__).resolve().parent;h=hashlib.sha256()
 for name in SOURCES:h.update(name.encode());h.update((root/name).read_bytes())
 return h.hexdigest()
def runtime():return {'python':sys.version.split()[0],'torch':str(torch.__version__),'numpy':str(np.__version__)}
def tree_identity(x):
 if isinstance(x,torch.Tensor):return {'tensor':str(x.dtype),'shape':list(x.shape),'sha256':hashlib.sha256(x.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()).hexdigest()}
 if isinstance(x,dict):
  require(all(type(k) in [str,int] for k in x),'Checkpoint key type');return {'dict':[[tree_identity(k),tree_identity(v)] for k,v in sorted(x.items(),key=lambda p:(type(p[0]).__name__,repr(p[0])))]}
 if isinstance(x,(tuple,list)):return {'tuple' if isinstance(x,tuple) else 'list':[tree_identity(v) for v in x]}
 require(x is None or type(x) in [str,bool,int,float],'Checkpoint value type');require(type(x) is not float or math.isfinite(x),'Nonfinite checkpoint value');return x
def payload_digest(x):return digest(tree_identity(x))
def map_tensors(x,fn):
 if isinstance(x,torch.Tensor):return fn(x)
 if isinstance(x,dict):return {k:map_tensors(v,fn) for k,v in x.items()}
 if isinstance(x,tuple):return tuple(map_tensors(v,fn) for v in x)
 if isinstance(x,list):return [map_tensors(v,fn) for v in x]
 return x
def cpu_tree(x):return map_tensors(x,lambda t:t.detach().cpu().clone())
def to_device(x,device):return map_tensors(x,lambda t:t.to(device))
def rng_state():
 n=np.random.get_state();return {'python':random.getstate(),'numpy':[n[0],n[1].tolist(),int(n[2]),int(n[3]),float(n[4])],'torch':torch.get_rng_state(),'cuda':torch.cuda.get_rng_state_all() if torch.cuda.is_available() else []}
def validate_rng(x):
 require(isinstance(x,dict) and set(x)=={'python','numpy','torch','cuda'},'RNG fields');require(isinstance(x['torch'],torch.Tensor) and x['torch'].dtype==torch.uint8 and x['torch'].shape==torch.Generator().get_state().shape,'Torch RNG');require(isinstance(x['python'],tuple) and len(x['python'])==3,'Python RNG');random.Random().setstate(x['python'])
 n=x['numpy'];require(isinstance(n,list) and len(n)==5 and n[0]=='MT19937' and len(n[1])==624 and all(integer(v,0,2**32-1) for v in n[1]) and integer(n[2],0,624) and integer(n[3],0,1) and type(n[4]) in [float,int] and math.isfinite(n[4]),'NumPy RNG');require(isinstance(x['cuda'],list) and all(isinstance(v,torch.Tensor) and v.dtype==torch.uint8 for v in x['cuda']),'CUDA RNG')
def restore_rng(x):
 validate_rng(x);random.setstate(x['python']);n=x['numpy'];np.random.set_state((n[0],np.array(n[1],dtype=np.uint32),n[2],n[3],n[4]));torch.set_rng_state(x['torch'])
 if x['cuda']:require(torch.cuda.is_available(),'CUDA RNG unavailable');torch.cuda.set_rng_state_all(x['cuda'])
def save(path,payload):
 path=Path(path);require(not path.exists(),'Checkpoint exists');temp=path.with_name('.'+path.name+'.tmp');require(not temp.exists(),'Partial checkpoint exists');x=cpu_tree(payload);x['payload_sha256']=payload_digest(x);torch.save(x,temp);temp.replace(path);return x['payload_sha256']
def load(path,kind):
 x=torch.load(path,map_location='cpu',weights_only=True);require(isinstance(x,dict) and x.get('kind')==kind and 'payload_sha256' in x,'Checkpoint kind');require(payload_digest({k:v for k,v in x.items() if k!='payload_sha256'})==x['payload_sha256'],'Payload checksum');require(x.get('source_sha256')==source_identity() and x.get('codec_sha256')==codec.IDENTITY,'Source/codec mismatch');require(x.get('runtime')==runtime(),'Runtime mismatch');return x
def validate_settings(s):
 fields={'updates','batch_questions','seed','lr','aux','device','precision','validate_every','validation_questions','save_every','threads','schedule'}
 require(isinstance(s,dict) and set(s)==fields,'Training settings');require(integer(s['updates'],1,100000) and integer(s['batch_questions'],1,64) and integer(s['seed'],0,2**31-1),'Training plan');require(integer(s['threads'],1,32) and integer(s['validate_every'],1) and integer(s['save_every'],1) and integer(s['validation_questions'],0,100000),'Training intervals');require(s['schedule']=='constant-v1' and s['device'] in ['cpu','cuda'] and s['precision'] in ['fp32','bf16'] and (s['device']=='cuda' or s['precision']=='fp32'),'Training precision/schedule')
 for key in ['lr','aux']:require(type(s[key]) in [int,float] and math.isfinite(s[key]) and (s[key]>0 if key=='lr' else s[key]>=0),'Training rate '+key)
def make_optimizer(model,settings):return torch.optim.AdamW(model.optimizer_groups(.01),lr=settings['lr'],betas=(.9,.95),eps=1e-8)
def validate_training(x):
 from model import Model,validate_config
 fields={'kind','source_sha256','codec_sha256','runtime','dataset_sha256','model_config','model','model_sha256','optimizer','step','sample_cursor','question_cursor','settings','schedule','rng','world_size','validation_history','payload_sha256'}
 require(isinstance(x,dict) and set(x)==fields and x['kind']=='training147-v1','Training fields');validate_config(x['model_config']);s=x['settings'];validate_settings(s)
 require(isinstance(x['dataset_sha256'],str) and re.fullmatch('[a-f0-9]{64}',x['dataset_sha256']),'Dataset identity');require(integer(x['step'],0,s['updates']) and integer(x['sample_cursor']) and integer(x['question_cursor']) and x['question_cursor']==x['step']*s['batch_questions'] and x['sample_cursor']==3*x['question_cursor'] and type(x['world_size']) is int and x['world_size']==1,'Training cursors/world size')
 require(digest(x['schedule'])==digest({'kind':'constant-v1','step':x['step'],'total_updates':s['updates'],'base_lr':s['lr']}),'Scheduler state');validate_rng(x['rng']);require(isinstance(x['model'],dict) and all(isinstance(v,torch.Tensor) and bool(torch.isfinite(v).all()) for v in x['model'].values()),'Finite model tensors')
 m=Model(x['model_config']);m.load_state_dict(x['model'],strict=True);require(m.identity()==x['model_sha256'],'Model identity');opt=make_optimizer(m,s);expected=opt.state_dict();actual=x['optimizer'];require(isinstance(actual,dict) and set(actual)=={'state','param_groups'} and isinstance(actual['state'],dict) and payload_digest(actual['param_groups'])==payload_digest(expected['param_groups']),'Optimizer hyperparameters/layout')
 param_list=[p for group in opt.param_groups for p in group['params']];require(all(type(k) is int for k in actual['state']) and set(actual['state'])<=set(range(len(param_list))),'Optimizer parameter IDs')
 names={id(p):name for name,p in m.named_parameters()};always_used={i for i,p in enumerate(param_list) if '.ff.experts.' not in names[id(p)]}
 require((not actual['state']) if x['step']==0 else always_used<=set(actual['state']),'Missing always-used optimizer state')
 for k,state in actual['state'].items():
  require(isinstance(state,dict) and set(state)=={'step','exp_avg','exp_avg_sq'},'Adam state fields');step=state['step'];require(isinstance(step,torch.Tensor) and step.ndim==0 and step.dtype==torch.float32 and float(step).is_integer() and 1<=float(step)<=x['step'],'Adam step')
  for name in ['exp_avg','exp_avg_sq']:
   t=state[name];require(isinstance(t,torch.Tensor) and t.shape==param_list[k].shape and t.dtype==param_list[k].dtype and bool(torch.isfinite(t).all()),'Adam moment '+name)
   if name=='exp_avg_sq':require(bool((t>=0).all()),'Negative Adam second moment')
 require(isinstance(x['validation_history'],list),'Validation history');last=0
 for row in x['validation_history']:
  require(set(row)=={'step','split','samples','target_ce','answer_region_ce'} and integer(row['step'],last+1,x['step']) and row['step']%s['validate_every']==0 and row['split']=='validation' and integer(row['samples'],1),'Validation record')
  require(all(type(row[k]) in [int,float] and math.isfinite(row[k]) and row[k]>=0 for k in ['target_ce','answer_region_ce']),'Validation values');last=row['step']
 require([row['step'] for row in x['validation_history']]==list(range(s['validate_every'],x['step']+1,s['validate_every'])),'Missing validation history')
 return m
def restore_model(x,device='cpu'):return validate_training(x).to(device)
