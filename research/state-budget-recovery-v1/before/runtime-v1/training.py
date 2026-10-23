"""SFT on complete short/trace/auto triplets; no private answer-file access."""
import os,math,random,time
import numpy as np
import torch
from common import require,integer,new_dir,write_json,write_jsonl,load_file,read_json,file_sha
from dataset import train_rows
from model import Model,DEFAULT,collate,loss_parts,validate_config
import codec,checkpoint
def group_triplets(rows):
 require(len(rows)%3==0,'Incomplete triplets');groups=[]
 for start in range(0,len(rows),3):
  group=rows[start:start+3];a=group[0];require([r['mode'] for r in group]==['short','trace','auto'],'Mode order');require(all(all(r[k]==a[k] for k in ['id','world_id','split','prompt','answer','certificate','teacher_mode','teacher_source']) for r in group),'Triplet identity');groups.append(group)
 return groups
def batch_at(groups,cursor,batch_questions,seed):
 n=len(groups);orders={};rows=[]
 for i in range(cursor,cursor+batch_questions):
  epoch=i//n
  if epoch not in orders:orders[epoch]=list(range(n));random.Random(seed+epoch).shuffle(orders[epoch])
  rows.extend(groups[orders[epoch][i%n]])
 return rows
def payload(m,opt,step,settings,data_id,validation):return {'kind':'training147-v1','source_sha256':checkpoint.source_identity(),'codec_sha256':codec.IDENTITY,'runtime':checkpoint.runtime(),'dataset_sha256':data_id,'model_config':m.config,'model':m.state_dict(),'model_sha256':m.identity(),'optimizer':opt.state_dict(),'step':step,'sample_cursor':3*step*settings['batch_questions'],'question_cursor':step*settings['batch_questions'],'settings':settings,'schedule':{'kind':'constant-v1','step':step,'total_updates':settings['updates'],'base_lr':settings['lr']},'rng':checkpoint.rng_state(),'world_size':1,'validation_history':validation}
def run(a):
 require(os.environ.get('WORLD_SIZE','1')=='1','Multi-process is a documented extension, not this CLI');settings={k:getattr(a,k) for k in ['updates','batch_questions','seed','lr','aux','device','precision','validate_every','validation_questions','save_every','threads']};settings['schedule']='constant-v1';checkpoint.validate_settings(settings);require(a.device!='cuda' or torch.cuda.is_available(),'CUDA unavailable');require(a.precision!='bf16' or torch.cuda.is_bf16_supported(),'BF16 unavailable')
 torch.set_num_threads(a.threads);random.seed(a.seed);np.random.seed(a.seed);torch.manual_seed(a.seed)
 if a.device=='cuda':torch.cuda.manual_seed_all(a.seed)
 rows,data_id=train_rows(a.data);groups=group_triplets(rows);config=validate_config(read_json(a.config)) if a.config else dict(DEFAULT);step=0;validation=[]
 if a.resume:
  previous=checkpoint.load(a.resume,'training147-v1');require(previous['settings']==settings and previous['dataset_sha256']==data_id and previous['model_config']==config,'Resume settings/data/model mismatch');m=checkpoint.restore_model(previous,a.device);step=previous['step'];validation=list(previous['validation_history'])
 else:m=Model(config).to(a.device)
 opt=checkpoint.make_optimizer(m,settings)
 if a.resume:opt.load_state_dict(previous['optimizer']);checkpoint.restore_rng(previous['rng'])
 stop=a.updates if a.stop_after is None else a.stop_after;require(integer(stop,step,a.updates),'Stop boundary');out=new_dir(a.out);logs=[];forwards=backwards=0;start=time.perf_counter();m.train()
 while step<stop:
  batch=batch_at(groups,step*a.batch_questions,a.batch_questions,a.seed);x,y,mask,am=collate(batch,a.device,config['context']);opt.zero_grad(set_to_none=True)
  with torch.autocast(device_type=a.device,dtype=torch.bfloat16,enabled=a.precision=='bf16'):value=m(x,mask);forwards+=1;loss,ce,ace,counts=loss_parts(value,y,am,a.aux)
  require(bool(torch.isfinite(loss)),'Nonfinite loss');loss.backward();backwards+=1;norm=torch.nn.utils.clip_grad_norm_(m.parameters(),1.);require(bool(torch.isfinite(norm)),'Nonfinite gradients');opt.step();step+=1
  logs.append({'step':step,'question_cursor':step*a.batch_questions,'sample_cursor':3*step*a.batch_questions,'samples':[r['sample_id'] for r in batch],'mode_counts':{mode:a.batch_questions for mode in ['short','trace','auto']},'loss':float(loss.detach()),'target_ce':float(ce.detach()),'answer_region_ce':float(ace.detach()),'balance_aux':float(value['aux'].detach()),**counts,'valid_input_tokens':int(mask.sum()),'grad_norm':float(norm),'lr':opt.param_groups[0]['lr'],'routing':value['routing']});write_jsonl(out/'metrics.jsonl',logs)
  if step%a.validate_every==0:
   val,_=load_file(a.data,'validation.jsonl');require(all(r['split']=='validation' for r in val),'Validation split');group_triplets(val);val=val[:3*a.validation_questions] if a.validation_questions else val;m.eval();ce_sum=answer_sum=0.;samples=0
   with torch.no_grad():
    for lo in range(0,len(val),3*a.batch_questions):
     group=val[lo:lo+3*a.batch_questions];xx,yy,mm,aa=collate(group,a.device,config['context'])
     with torch.autocast(device_type=a.device,dtype=torch.bfloat16,enabled=a.precision=='bf16'):value=m(xx,mm);forwards+=1;_,cv,av,ct=loss_parts(value,yy,aa,0.)
     ce_sum+=float(cv)*ct['samples'];answer_sum+=float(av)*ct['samples'];samples+=ct['samples']
   validation.append({'step':step,'split':'validation','samples':samples,'target_ce':ce_sum/samples,'answer_region_ce':answer_sum/samples});m.train()
  if step%a.save_every==0:checkpoint.save(out/f'checkpoint-step{step:06d}.pt',payload(m,opt,step,settings,data_id,validation))
 identity=checkpoint.save(out/'checkpoint.pt',payload(m,opt,step,settings,data_id,validation));report={'completed':step==a.updates,'step':step,'question_cursor':step*a.batch_questions,'sample_cursor':3*step*a.batch_questions,'parameters':m.parameter_count(),'model_sha256':m.identity(),'dataset_sha256':data_id,'payload_sha256':identity,'checkpoint_sha256':file_sha(out/'checkpoint.pt'),'settings':settings,'model_config':config,'forward_calls':forwards,'backward_calls':backwards,'optimizer_updates_this_invocation':len(logs),'validation':validation,'elapsed_seconds':time.perf_counter()-start,'scope':'Short diagnostics do not establish learned task ability'};write_json(out/'summary.json',report);print(report)
