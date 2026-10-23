"""Version-bound model/optimizer/RNG snapshots; validate before mutation."""
import copy,hashlib,random,math,sys
from pathlib import Path
import torch
from runtime import canonical,require,integer,file_sha,read,write,source_identity
import codec
from model import CONFIG,Transformer
def state_hash(obj):
 h=hashlib.sha256()
 def visit(x):
  if isinstance(x,torch.Tensor):
   t=x.detach().cpu().contiguous();h.update(canonical(['tensor',str(t.dtype),list(t.shape)]).encode());h.update(t.reshape(-1).view(torch.uint8).numpy().tobytes())
  elif isinstance(x,dict):
   h.update(b'dict')
   for key in sorted(x,key=lambda k:(type(k).__name__,str(k))):visit(key);visit(x[key])
  elif isinstance(x,(list,tuple)):
   h.update(type(x).__name__.encode())
   for item in x:visit(item)
  else:h.update(canonical([type(x).__name__,x]).encode())
 visit(obj);return h.hexdigest()
def rng_state():return {'python':random.getstate(),'torch':torch.get_rng_state(),'cuda':torch.cuda.get_rng_state_all() if torch.cuda.is_available() else []}
def snapshot(model,optimizer,scaler,context,step,attempt,trace,rngs):
 obj={'version':'proof-neural-v1','config':dict(CONFIG),'context':copy.deepcopy(context),'step':step,'attempt':attempt,'weights':copy.deepcopy(model.state_dict()),'optimizer':copy.deepcopy(optimizer.state_dict()),'scaler':copy.deepcopy(scaler.state_dict()),'rngs':copy.deepcopy(rngs),'trace':copy.deepcopy(trace)}
 return {'payload':obj,'sha256':state_hash(obj)}
def save(path,obj):
 path=Path(path);require(not path.exists(),'Checkpoint already exists');temp=path.with_suffix('.writing');require(not temp.exists(),'Checkpoint staging file exists');torch.save(obj,temp);temp.rename(path);write(path.with_suffix('.manifest.json'),{'file_sha256':file_sha(path),'payload_sha256':obj['sha256'],'source_sha256':obj['payload']['context']['source_sha256']})
def load(path):
 path=Path(path);manifest=read(path.with_suffix('.manifest.json'));require(file_sha(path)==manifest['file_sha256'],'Checkpoint file SHA mismatch')
 obj=torch.load(path,map_location='cpu',weights_only=True);require(type(obj) is dict and set(obj)=={'payload','sha256'} and state_hash(obj['payload'])==obj['sha256']==manifest['payload_sha256'],'Checkpoint payload digest mismatch');return obj
def validate(obj,model,optimizer,context):
 require(type(obj) is dict and set(obj)=={'payload','sha256'} and state_hash(obj['payload'])==obj['sha256'],'Checkpoint payload digest mismatch');p=obj['payload']
 require(set(p)=={'version','config','context','step','attempt','weights','optimizer','scaler','rngs','trace'} and p['version']=='proof-neural-v1','Checkpoint schema')
 require(p['config']==CONFIG and p['context']==context,'Checkpoint model/config/data/source/runtime changed');require(integer(p['step'],0,context['updates']) and integer(p['attempt'],p['step']),'Checkpoint progress')
 require(len(p['trace'])==p['attempt'] and sum(row['updated'] for row in p['trace'])==p['step'],'Trace/progress mismatch')
 updates=0
 for i,row in enumerate(p['trace']):
  require(type(row['updated']) is bool and row['attempt']==i+1,'Trace attempt order');updates+=row['updated'];require(row['optimizer_updates']==updates and math.isfinite(row['lr']) and 0<row['lr']<=context['lr'],'Trace update order')
 expect=model.state_dict();require(set(p['weights'])==set(expect),'Missing model tensors')
 for k,v in p['weights'].items():require(type(v) is torch.Tensor and v.shape==expect[k].shape and v.dtype==expect[k].dtype and torch.isfinite(v).all().item(),'Invalid model tensor '+k)
 require(torch.equal(p['weights']['token.weight'],p['weights']['head.weight']),'Tied weights disagree')
 opt=p['optimizer'];expected=optimizer.state_dict();params=list(model.parameters());require(set(opt)=={'state','param_groups'} and len(opt['param_groups'])==1,'Optimizer schema')
 group=opt['param_groups'][0];eg=expected['param_groups'][0];require(set(group)==set(eg) and group['params']==eg['params'],'Optimizer group identity')
 for key in eg:
  if key!='lr':require(group[key]==eg[key],'Optimizer hyperparameter changed')
 require(type(group['lr']) is float and 0<group['lr']<=context['lr'],'Invalid saved learning rate')
 if p['trace']:require(group['lr']==p['trace'][-1]['lr'],'Saved optimizer/scheduler mismatch')
 require(set(opt['state'])==(set(range(len(params))) if p['step'] else set()),'Missing optimizer state')
 for i,state in opt['state'].items():
  require(set(state)=={'step','exp_avg','exp_avg_sq'},'Optimizer slot schema')
  require(state['step'].numel()==1 and state['step'].item()==p['step'],'Optimizer step mismatch')
  for key in ['exp_avg','exp_avg_sq']:require(state[key].shape==params[i].shape and state[key].dtype==params[i].dtype and torch.isfinite(state[key]).all().item(),'Optimizer slot invalid')
 require(len(p['rngs'])==context['world_size'],'RNG rank count')
 for state in p['rngs']:
  require(set(state)=={'python','torch','cuda'},'RNG schema');random.Random().setstate(state['python']);require(type(state['torch']) is torch.Tensor and state['torch'].dtype==torch.uint8 and state['torch'].shape==torch.get_rng_state().shape,'CPU RNG shape/type');torch.Generator().set_state(state['torch']);require(len(state['cuda'])==context['cuda_device_count'],'CUDA RNG count')
  for rng in state['cuda']:require(type(rng) is torch.Tensor and rng.dtype==torch.uint8 and rng.ndim==1 and rng.numel()>0,'CUDA RNG schema')
 if context['precision']!='fp16':require(p['scaler']=={},'Unexpected scaler state')
 else:
  s=p['scaler'];require(set(s)=={'scale','growth_factor','backoff_factor','growth_interval','_growth_tracker'},'Scaler schema');require(all(type(s[k]) in [int,float] and math.isfinite(s[k]) for k in s),'Scaler finite values');require(s['scale']>0 and s['growth_factor']>1 and 0<s['backoff_factor']<1 and integer(s['growth_interval'],1) and integer(s['_growth_tracker'],0,s['growth_interval']-1),'Scaler bounds')
 return p
def restore(obj,model,optimizer,scaler,context,rank):
 p=validate(obj,model,optimizer,context);model.load_state_dict(p['weights']);optimizer.load_state_dict(p['optimizer']);scaler.load_state_dict(p['scaler']);rng=p['rngs'][rank];random.setstate(rng['python']);torch.set_rng_state(rng['torch'])
 if rng['cuda']:torch.cuda.set_rng_state_all(rng['cuda'])
 return p['step'],p['attempt'],copy.deepcopy(p['trace'])
def inference(path,data_identity,allowed_stages):
 obj=load(path);p=obj['payload'];c=p['context'];require(c['source_sha256']==source_identity() and c['data_identity']==data_identity and c['tokenizer_sha256']==codec.IDENTITY,'Inference source/data/tokenizer identity mismatch');require(c['stage'] in allowed_stages,'Wrong dependency stage')
 require(c['torch']==str(torch.__version__) and c['python']==list(sys.version_info[:3]),'Inference runtime changed; revalidate migration explicitly')
 model=Transformer();optimizer=torch.optim.AdamW(model.parameters(),lr=c['lr'],weight_decay=.01,betas=(.9,.95));validate(obj,model,optimizer,c);model.load_state_dict(p['weights']);model.eval();return model,{'file_sha256':file_sha(path),'payload_sha256':obj['sha256'],'stage':c['stage'],'updates':p['step']}
