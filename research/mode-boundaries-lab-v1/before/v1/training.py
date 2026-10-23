"""Paired-mode SFT: per-example target mean, then batch mean; no answer-file access."""
from pathlib import Path
import os,math,random,time
import numpy as np
import torch
from common import require,integer,new_dir,write_json,write_jsonl,load_file,read_json,file_sha
from dataset import train_rows
from model import Model,DEFAULT,collate,loss_parts,validate_config
import codec,checkpoint
def group_pairs(rows):
 require(len(rows)%2==0,'Unpaired training set');pairs=[]
 for i in range(0,len(rows),2):
  a,b=rows[i:i+2];require(a['id']==b['id'] and a['mode']=='fast' and b['mode']=='trace' and a['answer']==b['answer'] and a['certificate']==b['certificate'],'Training mode pair');pairs.append([a,b])
 return pairs
def batch_at(pairs,cursor,batch,seed):
 n=len(pairs);rows=[];orders={}
 for index in range(cursor,cursor+batch//2):
  epoch=index//n
  if epoch not in orders:orders[epoch]=list(range(n));random.Random(seed+epoch).shuffle(orders[epoch])
  rows.extend(pairs[orders[epoch][index%n]])
 return rows
def payload(m,opt,step,settings,data_id):return {'kind':'training146-v1','source_sha256':checkpoint.source_identity(),'codec_sha256':codec.IDENTITY,'dataset_sha256':data_id,'model_config':m.config,'model':m.state_dict(),'model_sha256':m.identity(),'optimizer':opt.state_dict(),'step':step,'cursor':step*settings['batch'],'pair_cursor':step*settings['batch']//2,'settings':settings,'schedule':{'kind':'constant-v1','step':step,'total_updates':settings['updates'],'base_lr':settings['lr']},'rng':checkpoint.rng_state(),'world_size':1}
def run(a):
 require(os.environ.get('WORLD_SIZE','1')=='1','Multi-process training is an extension design, not this CLI');require(integer(a.updates,1,100000) and integer(a.batch,2,128) and a.batch%2==0 and integer(a.seed,0,2**31-1) and integer(a.threads,1,32),'Training bounds');require(math.isfinite(a.lr) and a.lr>0 and math.isfinite(a.aux) and a.aux>=0,'Training rates');require(integer(a.validate_every,1) and integer(a.save_every,1) and integer(a.validation_limit,0,100000) and a.validation_limit%2==0,'Intervals');require(a.device in ['cpu','cuda'] and a.precision in ['fp32','bf16'],'Device/precision');require(a.device=='cuda' or a.precision=='fp32','CPU CLI reference is FP32');require(a.device!='cuda' or torch.cuda.is_available(),'CUDA unavailable');require(a.precision!='bf16' or torch.cuda.is_bf16_supported(),'BF16 unavailable')
 torch.set_num_threads(a.threads);random.seed(a.seed);np.random.seed(a.seed);torch.manual_seed(a.seed)
 if a.device=='cuda':torch.cuda.manual_seed_all(a.seed)
 rows,data_id=train_rows(a.data);pairs=group_pairs(rows);c=validate_config(read_json(a.config)) if a.config else dict(DEFAULT);settings={k:getattr(a,k) for k in ['updates','batch','seed','lr','aux','device','precision','validate_every','validation_limit','save_every','threads']};settings['schedule']='constant-v1';step=0
 if a.resume:
  previous=checkpoint.load(a.resume,'training146-v1');checkpoint.validate_training(previous);require(previous['settings']==settings and previous['dataset_sha256']==data_id and previous['model_config']==c,'Resume contract mismatch');m=checkpoint.restore_model(previous,a.device);step=previous['step']
 else:m=Model(c).to(a.device)
 opt=torch.optim.AdamW(m.parameters(),lr=a.lr,betas=(.9,.95),eps=1e-8,weight_decay=.01)
 if a.resume:opt.load_state_dict(previous['optimizer']);checkpoint.restore_rng(previous['rng'])
 stop=a.updates if a.stop_after is None else a.stop_after;require(integer(stop,step,a.updates),'Stop boundary');out=new_dir(a.out);logs=[];validation=[];forwards=backwards=0;start=time.time();m.train()
 while step<stop:
  batch=batch_at(pairs,step*a.batch//2,a.batch,a.seed);x,y,mask,am=collate(batch,a.device,c['context']);opt.zero_grad(set_to_none=True)
  with torch.autocast(device_type=a.device,dtype=torch.bfloat16,enabled=a.precision=='bf16'):result=m(x,mask);forwards+=1;loss,ce,answer_ce,counts=loss_parts(result,y,am,a.aux)
  require(bool(torch.isfinite(loss)),'Nonfinite loss');loss.backward();backwards+=1;norm=torch.nn.utils.clip_grad_norm_(m.parameters(),1.);require(bool(torch.isfinite(norm)),'Nonfinite gradient');opt.step();step+=1
  logs.append({'step':step,'cursor':step*a.batch,'pair_cursor':step*a.batch//2,'samples':[r['sample_id'] for r in batch],'mode_counts':{'fast':a.batch//2,'trace':a.batch//2},'loss':float(loss.detach()),'target_ce':float(ce.detach()),'answer_region_ce':float(answer_ce.detach()),'balance_aux':float(result['aux'].detach()),**counts,'valid_input_tokens':int(mask.sum()),'grad_norm':float(norm),'lr':opt.param_groups[0]['lr'],'routing':result['routing']});write_jsonl(out/'metrics.jsonl',logs)
  if step%a.validate_every==0:
   val,_=load_file(a.data,'validation.jsonl');require(all(r['split']=='validation' for r in val),'Validation split');val=val[:a.validation_limit] if a.validation_limit else val;m.eval();ce_sum=answer_sum=0.;samples=0
   with torch.no_grad():
    for lo in range(0,len(val),a.batch):
     group=val[lo:lo+a.batch];xx,yy,mm,aa=collate(group,a.device,c['context']);v=m(xx,mm);forwards+=1;_,cv,av,ct=loss_parts(v,yy,aa,0.);ce_sum+=float(cv)*ct['samples'];answer_sum+=float(av)*ct['samples'];samples+=ct['samples']
   validation.append({'step':step,'split':'validation','samples':samples,'target_ce':ce_sum/samples,'answer_region_ce':answer_sum/samples});m.train()
  if step%a.save_every==0:checkpoint.save(out/f'checkpoint-step{step:06d}.pt',payload(m,opt,step,settings,data_id))
 identity=checkpoint.save(out/'checkpoint.pt',payload(m,opt,step,settings,data_id));report={'completed':step==a.updates,'step':step,'cursor':step*a.batch,'parameters':sum(p.numel() for p in m.parameters()),'model_sha256':m.identity(),'dataset_sha256':data_id,'payload_sha256':identity,'checkpoint_sha256':file_sha(out/'checkpoint.pt'),'settings':settings,'model_config':c,'forward_calls':forwards,'backward_calls':backwards,'optimizer_updates_this_invocation':len(logs),'validation':validation,'elapsed_seconds':time.time()-start,'scope':'Short diagnostics are not evidence of learned task ability'};write_json(out/'summary.json',report);print(report)
