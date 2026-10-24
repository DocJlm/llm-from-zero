"""Own tensor/primitive checkpoints; checksums detect corruption, not authentication."""
from pathlib import Path
from dataclasses import asdict,fields
import hashlib,math,random,sys,re
import torch
import codec,cache,model
from common import require,integer,digest
BASE=['common.py','codec.py','model.py','cache.py','checkpoint.py','dataset.py','runtime_data.py']
def source_identity(kind):
 names=BASE+(['training.py','train.py'] if kind=='training149-v1' else ['generation.py','generate.py','sampling.py']);require(kind in ('training149-v1','generation149-v1'),'Checkpoint kind');return digest({n:hashlib.sha256((Path(__file__).parent/n).read_bytes()).hexdigest() for n in names})
def codec_identity():return digest({'vocab':codec.VOCAB,'bytes':[0,255],'structure':{n:getattr(codec,n) for n in ['PAD','BOS','USER','ASSIST','DIRECT','EVIDENCE','PATH','ANSWER','END_FIELD','EOS']}})
def runtime():return {'python':sys.version.split()[0],'torch':str(torch.__version__),'device':'cpu','dtype':str(torch.get_default_dtype()),'deterministic_algorithms':torch.are_deterministic_algorithms_enabled()}
def tree(x):
 if isinstance(x,torch.Tensor):return {'dtype':str(x.dtype),'shape':list(x.shape),'sha256':hashlib.sha256(x.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()).hexdigest()}
 if isinstance(x,dict):
  require(all(type(k) in (str,int) for k in x),'Payload key');return {'dict':[[tree(k),tree(v)] for k,v in sorted(x.items(),key=lambda kv:(type(kv[0]).__name__,repr(kv[0]))) ]}
 if isinstance(x,(list,tuple)):return {'tuple' if isinstance(x,tuple) else 'list':[tree(v) for v in x]}
 require(x is None or type(x) in (str,int,float,bool),'Payload type');require(type(x) is not float or math.isfinite(x),'Nonfinite metadata');return x
def payload_sha(x):return digest(tree(x))
def cpu_tree(x):
 if isinstance(x,torch.Tensor):return x.detach().cpu().clone()
 if isinstance(x,dict):return {k:cpu_tree(v) for k,v in x.items()}
 if isinstance(x,tuple):return tuple(cpu_tree(v) for v in x)
 if isinstance(x,list):return [cpu_tree(v) for v in x]
 return x
def generator_state(state):
 require(isinstance(state,torch.Tensor) and state.dtype==torch.uint8 and state.shape==torch.Generator().get_state().shape,'Generator state');torch.Generator().set_state(state)
def rng_state():return {'python':random.getstate(),'torch':torch.get_rng_state()}
def validate_rng(r):
 require(type(r) is dict and set(r)=={'python','torch'},'RNG fields');random.Random().setstate(r['python']);generator_state(r['torch'])
def restore_rng(r):validate_rng(r);random.setstate(r['python']);torch.set_rng_state(r['torch'])
def save(path,payload):
 path=Path(path);require(not path.exists(),'Checkpoint exists');temp=path.with_name('.'+path.name+'.tmp');require(not temp.exists(),'Partial checkpoint exists');state=cpu_tree(payload);require('payload_sha256' not in state,'Payload already signed');state['payload_sha256']=payload_sha(state);torch.save(state,temp);temp.replace(path);return state['payload_sha256']
def load(path,kind):
 state=torch.load(path,map_location='cpu',weights_only=True);require(type(state) is dict and state.get('kind')==kind and 'payload_sha256' in state,'Payload kind');require(payload_sha({k:v for k,v in state.items() if k!='payload_sha256'})==state['payload_sha256'],'Payload checksum');require(state.get('source_sha256')==source_identity(kind) and state.get('codec_sha256')==codec_identity() and state.get('runtime')==runtime(),'Source/codec/runtime');return state
def config(value):
 require(type(value) is dict and set(value)=={f.name for f in fields(model.Config)},'Model configuration fields');c=model.Config(**value);c.check();return c
def restore_model(state):
 c=config(state['model_config'])
 with torch.random.fork_rng(devices=[]):m=model.IndexReuseModel(c)
 expected=m.state_dict();actual=state['model'];require(type(actual) is dict and set(actual)==set(expected),'Model state fields')
 for k,v in actual.items():require(isinstance(v,torch.Tensor) and v.shape==expected[k].shape and v.dtype==expected[k].dtype and torch.isfinite(v).all().item(),'Model tensor')
 m.load_state_dict(actual,strict=True);require(cache.model_sha(m)==state['model_sha256'],'Model checksum');return m
def validate_settings(s):
 keys={'updates','batch_questions','seed','lr','min_lr','warmup','aux','threads','validate_every','validation_questions','schedule'};require(type(s) is dict and set(s)==keys,'Settings fields');require(integer(s['updates'],1,100000) and integer(s['batch_questions'],1,64) and integer(s['seed'],0,2**31-1) and integer(s['warmup'],0,s['updates']-1),'Training plan');require(integer(s['threads'],1,32) and integer(s['validate_every'],1,100000) and integer(s['validation_questions'],0,768) and s['schedule']=='warmup-cosine149-v1','Training controls');require(all(type(s[k]) in (int,float) and math.isfinite(s[k]) for k in ['lr','min_lr','aux']) and 0<s['min_lr']<=s['lr']<=1 and 0<=s['aux']<=1,'Training scales')
def lr_at(s,update):
 require(integer(update,1,s['updates']),'LR update')
 if s['warmup'] and update<=s['warmup']:return s['lr']*update/s['warmup']
 p=(update-s['warmup'])/(s['updates']-s['warmup']);return s['min_lr']+(s['lr']-s['min_lr'])*.5*(1+math.cos(math.pi*p))
def schedule(s,step):return {'kind':s['schedule'],'completed':step,'total_updates':s['updates'],'last_lr':lr_at(s,step) if step else None,'next_lr':lr_at(s,step+1) if step<s['updates'] else None}
def make_optimizer(m,s,step=0):
 groups=[{'params':[p for p in m.parameters() if p.ndim>=2],'weight_decay':.01},{'params':[p for p in m.parameters() if p.ndim<2],'weight_decay':0.}];return torch.optim.AdamW(groups,lr=lr_at(s,max(1,step)),betas=(.9,.95),eps=1e-8,foreach=False)
def training_payload(m,opt,step,s,data_id,history):
 return {'kind':'training149-v1','source_sha256':source_identity('training149-v1'),'codec_sha256':codec_identity(),'runtime':runtime(),'dataset_sha256':data_id,'model_config':asdict(m.cfg),'model':m.state_dict(),'model_sha256':cache.model_sha(m),'optimizer':opt.state_dict(),'step':step,'question_cursor':step*s['batch_questions'],'sample_cursor':2*step*s['batch_questions'],'settings':s,'schedule':schedule(s,step),'rng':rng_state(),'world_size':1,'validation_history':history}
def validate_training(x):
 keys={'kind','source_sha256','codec_sha256','runtime','dataset_sha256','model_config','model','model_sha256','optimizer','step','question_cursor','sample_cursor','settings','schedule','rng','world_size','validation_history','payload_sha256'};require(type(x) is dict and set(x)==keys and x['kind']=='training149-v1','Training fields');s=x['settings'];validate_settings(s);step=x['step'];require(integer(step,0,s['updates']) and type(x['world_size']) is int and x['world_size']==1 and integer(x['question_cursor'],0) and integer(x['sample_cursor'],0) and x['question_cursor']==step*s['batch_questions'] and x['sample_cursor']==2*x['question_cursor'],'Training cursor');require(type(x['dataset_sha256']) is str and re.fullmatch('[a-f0-9]{64}',x['dataset_sha256']) is not None,'Dataset identity');require(x['schedule']==schedule(s,step),'Schedule');validate_rng(x['rng']);m=restore_model(x);opt=make_optimizer(m,s,step);expected=opt.state_dict();actual=x['optimizer'];require(type(actual) is dict and set(actual)=={'state','param_groups'} and payload_sha(actual['param_groups'])==payload_sha(expected['param_groups']),'Optimizer groups/plan')
 params=[p for g in opt.param_groups for p in g['params']];names={id(p):n for n,p in m.named_parameters()};mandatory={i for i,p in enumerate(params) if s['aux']>0 or '.indexer.' not in names[id(p)]};require(type(actual['state']) is dict and set(actual['state'])==(mandatory if step else set()),'Adam state coverage')
 for i,st in actual['state'].items():
  require(type(st) is dict and set(st)=={'step','exp_avg','exp_avg_sq'},'Adam fields');t=st['step'];require(isinstance(t,torch.Tensor) and t.ndim==0 and t.dtype==torch.float32 and float(t)==step,'Adam step')
  for key in ['exp_avg','exp_avg_sq']:
   t=st[key];require(isinstance(t,torch.Tensor) and t.shape==params[i].shape and t.dtype==params[i].dtype and torch.isfinite(t).all().item(),'Adam moment');require(key!='exp_avg_sq' or (t>=0).all().item(),'Negative Adam variance')
 history=x['validation_history'];require(type(history) is list and [r['step'] for r in history]==list(range(s['validate_every'],step+1,s['validate_every'])),'Validation steps')
 for row in history:
  require(set(row)=={'step','split','samples','main_ce','index_kl','main_targets','index_queries','teacher_skipped_queries'} and row['split']=='validation' and integer(row['step'],1,step) and integer(row['samples'],2,1536) and row['samples']==2*(s['validation_questions'] or 768),'Validation fields/count');require(all(type(row[k]) in (int,float) and math.isfinite(row[k]) and row[k]>=(-1e-6 if k=='index_kl' else 0) for k in ['main_ce','index_kl']),'Validation losses');require(integer(row['main_targets'],1) and integer(row['index_queries'],0) and integer(row['teacher_skipped_queries'],0),'Validation denominators');require(s['aux']>0 or row['index_queries']==0,'Disabled teacher count')
 return m
