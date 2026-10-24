import argparse
import torch
from common import new_dir,write_json,write_rows
from model import Config
from runtime_data import Data
import checkpoint,training,audit
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);p.add_argument('--resume');p.add_argument('--teacher');p.add_argument('--stop-after',type=int);p.add_argument('--merge',type=int)
for key,value in training.DEFAULTS.items():
    if key=='schedule':continue
    p.add_argument('--'+key.replace('_','-'),type=type(value),default=None)
a=p.parse_args();out=new_dir(a.out);threads=a.threads or 1;torch.set_num_threads(threads);torch.use_deterministic_algorithms(True);events=audit.enable(a.data,'train');data=Data(a.data);groups=data.groups('train');vg=data.groups('validation')
resume=checkpoint.load(a.resume,'training150-v1') if a.resume else None;teacher=checkpoint.load(a.teacher,'training150-v1') if a.teacher else None
s=dict(training.DEFAULTS if resume is None else resume['settings'])
for key in training.DEFAULTS:
    value=getattr(a,key,None)
    if value is not None:s[key]=value
if resume is None and s['stage']=='draft' and a.updates is None:s['updates']=500
saved=resume or teacher
if saved is not None:
    if a.merge is not None and a.merge!=saved['model_config']['merge']:raise ValueError('merge differs from saved model')
    config=Config(**saved['model_config'])
else:config=Config(merge=a.merge or 2,max_length=512 if (a.merge or 2)==2 else 1024)
state=training.train(data,groups,vg,s,config,a.stop_after,resume,teacher);checksum=checkpoint.save(out/'checkpoint.pt',state)
write_rows(out/'training.jsonl',state['training_log']);write_json(out/'validation.json',state['validation_history']);write_json(out/'read-audit.json',events)
write_json(out/'result.json',{'stage':s['stage'],'step':state['step'],'settings':s,'best_step':None if state['best'] is None else state['best']['step'],'payload_sha256':checksum,'target_sha256':state['target_sha256'],'draft_sha256':state['draft_sha256'],'dataset_sha256':state['dataset_sha256'],'cumulative_counters':state['counters'],'full_learning_executed':state['step']==s['updates'] and s['updates']>=500,'scope':'Configured run only; smoke settings do not establish learning quality'})
print({'stage':s['stage'],'step':state['step'],'best_step':None if state['best'] is None else state['best']['step'],'counters':state['counters']})
