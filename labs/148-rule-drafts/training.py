"""CPU reference training; explicit triplets, per-sample main/MTP denominators."""
import os,time,random,dataclasses
import numpy as np
import torch
import checkpoint,codec,cache,model
from model import RuleDraftModel,Config,collate,loss_terms
from dataset import training_rows,batch_at
from common import require,integer,new_dir,write_json,write_jsonl,file_sha
def payload(m,opt,step,s,data_id,validation,steps):return {'kind':'training148-v1','source_sha256':checkpoint.source_identity(),'codec_sha256':codec.IDENTITY,'runtime':checkpoint.runtime(),'dataset_sha256':data_id,'model_config':dataclasses.asdict(m.cfg),'model':m.state_dict(),'model_sha256':cache.model_sha(m),'optimizer':opt.state_dict(),'optimizer_steps':steps,'step':step,'question_cursor':step*s['batch_questions'],'sample_cursor':3*step*s['batch_questions'],'settings':s,'schedule':{'kind':'constant-v1','step':step,'total_updates':s['updates'],'lr':s['lr']},'rng':checkpoint.rng_state(),'world_size':1,'validation_history':validation}
def run(a):
 require(os.environ.get('WORLD_SIZE','1')=='1','Distributed training is an extension design');s={k:getattr(a,k) for k in ['updates','batch_questions','seed','lr','aux','threads','validate_every','validation_questions']};s['schedule']='constant-v1';checkpoint.validate_settings(s);torch.set_num_threads(a.threads);random.seed(a.seed);np.random.seed(a.seed);torch.manual_seed(a.seed);groups,data_id=training_rows(a.data);step=0;validation=[];steps={}
 if a.resume:
  previous=checkpoint.load(a.resume,'training148-v1');require(previous['settings']==s and previous['dataset_sha256']==data_id,'Resume data/plan mismatch');m=checkpoint.validate_training(previous);step=previous['step'];validation=list(previous['validation_history']);steps=dict(previous['optimizer_steps'])
 else:m=RuleDraftModel()
 opt=checkpoint.make_optimizer(m,s)
 if a.resume:opt.load_state_dict(previous['optimizer']);checkpoint.restore_rng(previous['rng'])
 stop=a.updates if a.stop_after is None else a.stop_after;require(integer(stop,step,a.updates),'Training stop');out=new_dir(a.out);logs=[];backward=0;start=time.perf_counter();params=[p for g in opt.param_groups for p in g['params']];m.train()
 while step<stop:
  rows=batch_at(groups,step*a.batch_questions,a.batch_questions,a.seed);batch=collate(rows);opt.zero_grad(set_to_none=True);result=loss_terms(m,batch,a.aux);loss=result['loss'];require(torch.isfinite(loss).item(),'Nonfinite loss');loss.backward();backward+=1;norm=torch.nn.utils.clip_grad_norm_(m.parameters(),1.);require(torch.isfinite(norm).item(),'Nonfinite gradient')
  for i,p in enumerate(params):
   if p.grad is not None:steps[i]=steps.get(i,0)+1
  opt.step();step+=1;logs.append({'step':step,'question_cursor':step*a.batch_questions,'sample_cursor':3*step*a.batch_questions,'sample_ids':[r['id'] for r in rows],'loss':float(loss.detach()),'main_ce':float(result['main_per_sample'].mean().detach()),'mtp_ce':float(result['aux_per_sample'].mean().detach()),'main_counts':result['main_counts'].tolist(),'mtp_counts':result['aux_counts'].tolist(),'aux_empty_samples':result['aux_empty_samples'],'valid_input_tokens':int(batch['valid'].sum()),'grad_norm':float(norm),'lr':opt.param_groups[0]['lr']})
  if step%a.validate_every==0:
   vg,vid=training_rows(a.data,'validation');require(vid==data_id,'Validation data identity');vg=vg[:a.validation_questions] if a.validation_questions else vg;vr=[r for g in vg for r in g];m.eval();tot_main=tot_aux=0.;samples=main_targets=aux_targets=0
   with torch.no_grad():
    for i in range(0,len(vr),3*a.batch_questions):
     result=loss_terms(m,collate(vr[i:i+3*a.batch_questions]),a.aux);tot_main+=float(result['main_per_sample'].sum());tot_aux+=float(result['aux_per_sample'].sum());samples+=len(result['main_counts']);main_targets+=int(result['main_counts'].sum());aux_targets+=int(result['aux_counts'].sum())
   validation.append({'step':step,'split':'validation','samples':samples,'main_ce':tot_main/samples,'mtp_ce':tot_aux/samples,'main_targets':main_targets,'mtp_targets':aux_targets});m.train()
 identity=checkpoint.save(out/'checkpoint.pt',payload(m,opt,step,s,data_id,validation,steps));write_jsonl(out/'metrics.jsonl',logs);report={'completed':step==a.updates,'step':step,'settings':s,'parameters':sum(p.numel() for p in m.parameters()),'model_sha256':cache.model_sha(m),'dataset_sha256':data_id,'payload_sha256':identity,'checkpoint_sha256':file_sha(out/'checkpoint.pt'),'backward_calls':backward,'optimizer_updates_this_invocation':len(logs),'model_counters':model.COUNTERS,'validation':validation,'elapsed_seconds':time.perf_counter()-start,'scope':'Limited CPU diagnostics, not learned-quality evidence'};write_json(out/'summary.json',report);print(report)
