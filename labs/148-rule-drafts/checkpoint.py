"""Own tensor-only payloads, precise optimizer/RNG/plan validation.
Checksums detect corruption, not authentication. No upstream checkpoint loading.
"""
from pathlib import Path
import hashlib,math,random,sys,re,dataclasses
import numpy as np
import torch
import codec,cache
from model import RuleDraftModel,Config
from common import require,digest,integer
SOURCES=['common.py','codec.py','oracle.py','model.py','cache.py','dataset.py','checkpoint.py','training.py','sampling.py','generation.py','scoring.py']
def source_identity():
 root=Path(__file__).resolve().parent;h=hashlib.sha256()
 for name in SOURCES:h.update(name.encode());h.update((root/name).read_bytes())
 return h.hexdigest()
def runtime():return {'python':sys.version.split()[0],'torch':str(torch.__version__),'numpy':str(np.__version__)}
def tree_identity(x):
 if isinstance(x,torch.Tensor):return {'dtype':str(x.dtype),'shape':list(x.shape),'sha256':hashlib.sha256(x.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()).hexdigest()}
 if isinstance(x,dict):
  require(all(type(k) in (str,int) for k in x),'Payload key type');return {'dict':[[tree_identity(k),tree_identity(v)] for k,v in sorted(x.items(),key=lambda p:(type(p[0]).__name__,repr(p[0])))]}
 if isinstance(x,(tuple,list)):return {'tuple' if isinstance(x,tuple) else 'list':[tree_identity(v) for v in x]}
 require(x is None or type(x) in (str,bool,int,float),'Payload value type');require(type(x) is not float or math.isfinite(x),'Nonfinite metadata');return x
def payload_digest(x):return digest(tree_identity(x))
def cpu_tree(x):
 if isinstance(x,torch.Tensor):return x.detach().cpu().clone()
 if isinstance(x,dict):return {k:cpu_tree(v) for k,v in x.items()}
 if isinstance(x,tuple):return tuple(cpu_tree(v) for v in x)
 if isinstance(x,list):return [cpu_tree(v) for v in x]
 return x
def rng_state():
 n=np.random.get_state();return {'python':random.getstate(),'numpy':[n[0],n[1].tolist(),int(n[2]),int(n[3]),float(n[4])],'torch':torch.get_rng_state()}
def validate_generator_state(s):
 require(isinstance(s,torch.Tensor) and s.dtype==torch.uint8 and s.shape==torch.Generator().get_state().shape,'Generator state');torch.Generator().set_state(s)
def validate_rng(s):
 require(isinstance(s,dict) and set(s)=={'python','numpy','torch'},'RNG fields');validate_generator_state(s['torch']);random.Random().setstate(s['python']);n=s['numpy'];require(isinstance(n,list) and len(n)==5 and n[0]=='MT19937' and len(n[1])==624 and all(integer(v,0,2**32-1) for v in n[1]) and integer(n[2],0,624) and integer(n[3],0,1) and type(n[4]) in (int,float) and math.isfinite(n[4]),'NumPy RNG');np.random.RandomState().set_state((n[0],np.array(n[1],dtype=np.uint32),n[2],n[3],n[4]))
def restore_rng(s):
 validate_rng(s);random.setstate(s['python']);n=s['numpy'];np.random.set_state((n[0],np.array(n[1],dtype=np.uint32),n[2],n[3],n[4]));torch.set_rng_state(s['torch'])
def save(path,payload):
 path=Path(path);require(not path.exists(),'Checkpoint exists');temp=path.with_name('.'+path.name+'.tmp');require(not temp.exists(),'Partial checkpoint exists');x=cpu_tree(payload);x['payload_sha256']=payload_digest(x);torch.save(x,temp);temp.replace(path);return x['payload_sha256']
def load(path,kind):
 x=torch.load(path,map_location='cpu',weights_only=True);require(isinstance(x,dict) and x.get('kind')==kind and 'payload_sha256' in x,'Checkpoint kind');require(payload_digest({k:v for k,v in x.items() if k!='payload_sha256'})==x['payload_sha256'],'Payload checksum');require(x.get('source_sha256')==source_identity() and x.get('codec_sha256')==codec.IDENTITY and x.get('runtime')==runtime(),'Source/codec/runtime identity');return x
def validate_settings(s):
 require(isinstance(s,dict) and set(s)=={'updates','batch_questions','seed','lr','aux','threads','validate_every','validation_questions','schedule'},'Training settings');require(integer(s['updates'],1,100000) and integer(s['batch_questions'],1,64) and integer(s['seed'],0,2**31-1),'Training plan');require(integer(s['threads'],1,32) and integer(s['validate_every'],1,100000) and integer(s['validation_questions'],0,384) and s['schedule']=='constant-v1','Training controls')
 require(type(s['lr']) in (int,float) and math.isfinite(s['lr']) and 0<s['lr']<=1 and type(s['aux']) in (int,float) and math.isfinite(s['aux']) and 0<=s['aux']<=1,'Training rates')
def optimizer_groups(m):return [{'params':[p for n,p in m.named_parameters() if p.ndim>=2],'weight_decay':.01},{'params':[p for n,p in m.named_parameters() if p.ndim<2],'weight_decay':0.}]
def make_optimizer(m,s):return torch.optim.AdamW(optimizer_groups(m),lr=s['lr'],betas=(.9,.95),eps=1e-8)
def restore_model(x):
 require(isinstance(x['model_config'],dict),'Model config');c=Config(**x['model_config']);c.check();require(all(isinstance(v,torch.Tensor) and torch.isfinite(v).all().item() for v in x['model'].values()),'Finite model')
 with torch.random.fork_rng(devices=[]):m=RuleDraftModel(c)
 m.load_state_dict(x['model'],strict=True);require(cache.model_sha(m)==x['model_sha256'],'Model digest');return m
def validate_training(x):
 fields={'kind','source_sha256','codec_sha256','runtime','dataset_sha256','model_config','model','model_sha256','optimizer','optimizer_steps','step','question_cursor','sample_cursor','settings','schedule','rng','world_size','validation_history','payload_sha256'}
 require(isinstance(x,dict) and set(x)==fields and x['kind']=='training148-v1','Training fields');s=x['settings'];validate_settings(s);require(isinstance(x['dataset_sha256'],str) and re.fullmatch('[a-f0-9]{64}',x['dataset_sha256']),'Dataset identity')
 require(integer(x['step'],0,s['updates']) and integer(x['question_cursor'],0,10**9) and integer(x['sample_cursor'],0,10**9) and x['question_cursor']==x['step']*s['batch_questions'] and x['sample_cursor']==3*x['question_cursor'] and type(x['world_size']) is int and x['world_size']==1,'Training cursors/world size');require(x['schedule']=={'kind':'constant-v1','step':x['step'],'total_updates':s['updates'],'lr':s['lr']},'Scheduler');validate_rng(x['rng']);m=restore_model(x);opt=make_optimizer(m,s);expected=opt.state_dict();actual=x['optimizer'];require(isinstance(actual,dict) and set(actual)=={'state','param_groups'} and isinstance(actual['state'],dict) and payload_digest(actual['param_groups'])==payload_digest(expected['param_groups']),'Optimizer layout/rates')
 params=[p for g in opt.param_groups for p in g['params']];names={id(p):n for n,p in m.named_parameters()};steps=x['optimizer_steps'];require(isinstance(steps,dict) and set(steps)==set(actual['state']) and all(integer(k,0,len(params)-1) and integer(v,1,x['step']) for k,v in steps.items()),'Optimizer step ledger')
 always={i for i,p in enumerate(params) if '.experts.' not in names[id(p)]};require((not actual['state']) if x['step']==0 else always<=set(actual['state']),'Missing mandatory Adam state')
 for i,state in actual['state'].items():
  require(isinstance(state,dict) and set(state)=={'step','exp_avg','exp_avg_sq'},'Adam fields');step=state['step'];require(isinstance(step,torch.Tensor) and step.ndim==0 and step.dtype==torch.float32 and float(step)==steps[i],'Adam step mismatch')
  for key in ['exp_avg','exp_avg_sq']:
   t=state[key];require(isinstance(t,torch.Tensor) and t.shape==params[i].shape and t.dtype==params[i].dtype and torch.isfinite(t).all().item(),'Adam moment shape/finite');require(key!='exp_avg_sq' or torch.all(t>=0).item(),'Negative Adam variance')
 require(isinstance(x['validation_history'],list),'Validation history');history=x['validation_history'];expected_steps=list(range(s['validate_every'],x['step']+1,s['validate_every']));require([r['step'] for r in history]==expected_steps,'Validation history steps')
 for r in history:
  require(set(r)=={'step','split','samples','main_ce','mtp_ce','main_targets','mtp_targets'} and r['split']=='validation' and integer(r['samples'],1,1152),'Validation fields');require(r['samples']==3*s['validation_questions'] if s['validation_questions'] else r['samples']==1152,'Validation sample count');require(all(type(r[k]) in (int,float) and math.isfinite(r[k]) and r[k]>=0 for k in ['main_ce','mtp_ce']),'Validation values');require(integer(r['main_targets'],1,10**8) and integer(r['mtp_targets'],0,10**8),'Validation targets')
 return m
