"""Supervised DDP and whole-problem RL gradient reduction; CPU short runs are bounded."""
import contextlib,copy,math,os,random,sys,time
from pathlib import Path
import torch
import torch.distributed as dist
from runtime import require,integer,device_for,source_identity,digest,file_sha,new_output,write
from corpus import data_bundle,g_examples,load_corpus,expand,indices
from model import Transformer,CONFIG,collate,loss_parts,normalized_loss
import checkpointing as cp
import codec,rl
def learning_rate(step,total,base):
 warmup=min(100,total);factor=(step+1)/warmup if step<warmup else .1+.9*.5*(1+math.cos(math.pi*(step-warmup)/max(1,total-warmup)))
 return base*factor
def run(a):
 require(not Path(a.out).exists(),'Output already exists')
 for name in ['updates','global_batch','sample_tokens','max_attempts']:require(integer(getattr(a,name),1),name+' must be positive')
 require(integer(a.sample_tokens,1,4096) and integer(a.seed,0,2**32-1) and math.isfinite(a.lr) and 0<a.lr<=1,'Invalid sampling, seed or learning rate')
 require(a.stop_after is None or integer(a.stop_after,1,a.updates-1),'stop-after must be an interior update boundary')
 require(a.stage=='G' or bool(a.source),'Non-G stages require --source');require((a.stage=='F')==bool(a.verifier),'Only F requires --verifier');require((a.stage in ['V','F'])==bool(a.corpus),'V/F require offline corpus; G/RL do not')
 require(a.stage!='G' or a.source is None,'G starts from scratch');require(a.threads>=1 and 0<=a.dev_problems<=64,'Invalid diagnostic limits')
 torch.set_num_threads(a.threads);device=device_for(a.device,a.precision);rank=0;world=1;distributed=a.distributed=='ddp'
 if distributed:
  require('RANK' in os.environ and 'WORLD_SIZE' in os.environ,'Launch distributed training using torchrun')
  rank=int(os.environ['RANK']);world=int(os.environ['WORLD_SIZE']);require(world in [2,4,8],'Supported world sizes:2,4,8')
  if a.device=='cuda':torch.cuda.set_device(int(os.environ['LOCAL_RANK']));device=torch.device('cuda',int(os.environ['LOCAL_RANK']))
  dist.init_process_group(backend='nccl' if a.device=='cuda' else 'gloo')
 require(a.global_batch%world==0,'global-batch must divide world size');require(a.stage!='G-RL' or a.precision=='fp32','RL replay currently requires fp32; mixed-precision supervised training is supported')
 random.seed(a.seed);torch.manual_seed(a.seed)
 problems,metadata,refs,data_identity=data_bundle(a.data);split_map={p['id']:m['split'] for p,m in zip(problems,metadata)};train_problems=[p for p,m in zip(problems,metadata) if m['split']=='train']
 model=Transformer();dependencies={};corpus_manifest=None
 if a.source:
  source,dependencies['G']=cp.inference(a.source,data_identity,['G','G-RL']);model.load_state_dict(source.state_dict())
 if a.verifier:_,dependencies['V']=cp.inference(a.verifier,data_identity,['V'])
 if a.corpus:
  examples,corpus_manifest=load_corpus(a.corpus,a.stage,data_identity);require(corpus_manifest['source_sha256']==source_identity(),'Corpus source version changed');require(corpus_manifest['dependencies']['G']==dependencies['G'],'G dependency differs from corpus')
  if a.stage=='F':require(corpus_manifest['dependencies']['V']==dependencies['V'] and corpus_manifest['accept']==a.accept,'Verifier/acceptance differs from corpus')
 else:examples=g_examples(problems,metadata,refs)
 train=expand(examples,'train',split_map);dev=expand(examples,'dev',split_map);model.to(device);optimizer=torch.optim.AdamW(model.parameters(),lr=a.lr,betas=(.9,.95),weight_decay=.01);scaler=torch.amp.GradScaler('cuda',enabled=a.precision=='fp16')
 context={'stage':a.stage,'source_sha256':source_identity(),'data_identity':data_identity,'tokenizer_sha256':codec.IDENTITY,'corpus_identity':digest(examples),'dependencies':dependencies,'accept':a.accept,'updates':a.updates,'max_attempts':a.max_attempts,'global_batch':a.global_batch,'seed':a.seed,'lr':a.lr,'warmup':min(100,a.updates),'sample_tokens':a.sample_tokens,'device':a.device,'precision':a.precision,'world_size':world,'cuda_device_count':torch.cuda.device_count() if a.device=='cuda' else 0,'torch':str(torch.__version__),'python':list(sys.version_info[:3]),'threads':a.threads,'train_problem_ids':sorted({row['problem_id'] for row in train}),'train_windows':len(train),'window_context':256,'window_target_stride':128,'dev_problems':a.dev_problems,'distributed_gradient_mode':'manual_SUM_whole_problem_RL' if a.stage=='G-RL' else 'DDP_average_with_global_token_denominators'}
 step=attempt=0;trace=[]
 if a.resume:step,attempt,trace=cp.restore(cp.load(a.resume),model,optimizer,scaler,context,rank);require(step<a.updates and attempt<a.max_attempts,'Terminal/no-budget checkpoint cannot resume')
 else:random.seed(a.seed+rank);torch.manual_seed(a.seed+rank)
 stop=a.stop_after if a.stop_after is not None else a.updates;require(step<stop,'Resume requires new updates')
 wrapped=torch.nn.parallel.DistributedDataParallel(model,device_ids=[device.index] if a.device=='cuda' else None) if distributed and a.stage!='G-RL' else model
 if rank==0:out=new_output(a.out)
 else:out=Path(a.out)
 if distributed:dist.barrier()
 start_time=time.perf_counter();peak=0
 if a.device=='cuda':torch.cuda.reset_peak_memory_stats(device)
 while step<stop and attempt<a.max_attempts:
  optimizer.zero_grad(set_to_none=True);lr=learning_rate(step,a.updates,a.lr)
  for group in optimizer.param_groups:group['lr']=lr
  chosen=indices(attempt,a.global_batch,len(train_problems) if a.stage=='G-RL' else len(train),a.seed);local=chosen[rank::world];groups=None
  if a.stage=='G-RL':
   model.eval();groups=rl.rollout(model,[train_problems[i] for i in local],a.seed+attempt*100000+rank*1000,a.sample_tokens)
   local_tokens=sum(len(s['raw']['tokens']) for g in groups if g['keep'] for s in g['samples']);count=torch.tensor(local_tokens,dtype=torch.long,device=device)
   if distributed:dist.all_reduce(count)
   updated=bool(count);loss_total=0.
   if updated:
    for group in groups:
     if not group['keep']:continue
     for sample,adv in zip(group['samples'],group['advantages']):
      new=rl.token_logprobs(model,group['prefix'],sample['raw']['tokens']);old=torch.tensor(sample['raw']['old_logprobs'],device=device);loss=rl.clipped_objective(new,old,adv)/count;require(torch.isfinite(loss),'Nonfinite RL objective');loss.backward();loss_total+=float(loss.detach())
    # SUM is deliberate: every local objective already uses the global token denominator.
    if distributed:
     for parameter in model.parameters():
      if parameter.grad is None:parameter.grad=torch.zeros_like(parameter)
      dist.all_reduce(parameter.grad)
   metrics={'objective_local':loss_total,'global_kept_tokens':int(count),'local_groups':groups,'kept_groups_local':sum(g['keep'] for g in groups),'group_filter':'population std>=0.02, four samples per original problem'}
  else:
   model.train();x,y,kinds=collate([train[i] for i in local],device);amp=torch.autocast(device_type='cuda',dtype=torch.bfloat16 if a.precision=='bf16' else torch.float16) if a.precision!='fp32' else contextlib.nullcontext()
   with amp:sums,counts=loss_parts(wrapped(x),y,kinds)
   global_counts=counts.clone()
   if distributed:dist.all_reduce(global_counts)
   loss=normalized_loss(sums,global_counts,world,a.stage);require(torch.isfinite(loss),'Nonfinite supervised loss');scaler.scale(loss).backward();updated=True
   report_sums=sums.detach().clone()
   if distributed:dist.all_reduce(report_sums)
   metrics={'loss_by_group':[float(report_sums[i]/global_counts[i]) if global_counts[i] else None for i in range(3)],'global_token_counts':global_counts.tolist(),'window_indices_global':chosen,'problem_ids_global':[train[i]['problem_id'] for i in chosen]}
  if updated:
   if a.stage!='G-RL':scaler.unscale_(optimizer)
   finite=torch.tensor(int(all(p.grad is None or torch.isfinite(p.grad).all().item() for p in model.parameters())),device=device)
   if distributed:dist.all_reduce(finite,op=dist.ReduceOp.MIN)
   if not finite:
    if a.precision!='fp16':raise ValueError('Nonfinite gradient')
    updated=False;scaler.update(new_scale=scaler.get_scale()/2)
   else:
    norm=float(torch.nn.utils.clip_grad_norm_(model.parameters(),1.))
    if a.stage=='G-RL':optimizer.step()
    else:scaler.step(optimizer);scaler.update()
    step+=1;metrics['gradient_norm_before_clip']=norm
  if a.stage=='G-RL' and distributed:
   all_metrics=[None]*world;dist.all_gather_object(all_metrics,metrics);metrics={'ranks':all_metrics}
  attempt+=1;trace.append({'attempt':attempt,'optimizer_updates':step,'updated':updated,'lr':lr,'metrics':metrics})
 rngs=[cp.rng_state()]
 if distributed:rngs=[None]*world;dist.all_gather_object(rngs,cp.rng_state())
 checkpoint=cp.snapshot(model,optimizer,scaler,context,step,attempt,trace,rngs)
 if rank==0:
  cp.save(out/'checkpoint.pt',checkpoint);model.eval();dev_rows=[];seen=set()
  with torch.no_grad():
   for row in dev:
    if row['problem_id'] in seen or len(seen)>=a.dev_problems:continue
    seen.add(row['problem_id']);x,y,kinds=collate([row],device);sums,counts=loss_parts(model(x),y,kinds);dev_rows.append({'problem_id':row['problem_id'],'output_offset':row['output_offset'],'loss_sum':sums.tolist(),'tokens':counts.tolist()})
  parameters=sum(p.numel() for p in model.parameters());seconds=time.perf_counter()-start_time
  result={'stage':a.stage,'context':context,'parameters':parameters,'trainable_parameters':sum(p.numel() for p in model.parameters() if p.requires_grad),'optimizer_updates':step,'rollout_or_training_attempts':attempt,'registered_budget_reached':step==a.updates,'full_design_budget_reached':step>=({'G':2000,'V':2000,'F':1000,'G-RL':1000}[a.stage]),'checkpoint_payload_sha256':checkpoint['sha256'],'weights_sha256':cp.state_hash(model.state_dict()),'optimizer_sha256':cp.state_hash(optimizer.state_dict()),'trace':trace,'dev_diagnostic':{'scope':'First target window per listed dev problem; teacher-forced loss, not whole-proof quality; no threshold selection','rows':dev_rows},'wall_seconds':seconds,'peak_cuda_bytes':torch.cuda.max_memory_allocated(device) if a.device=='cuda' else None,'status':'finished' if step==a.updates else 'paused_at_update_boundary' if step==stop else 'attempt_budget_exhausted','scope':'Original small neural experiment; no pretrained MiniMax weights or natural-language theorem proving claim'}
  write(out/'training.json',result);print({k:result[k] for k in ['stage','parameters','optimizer_updates','rollout_or_training_attempts','status']})
 if distributed:dist.barrier();dist.destroy_process_group()
