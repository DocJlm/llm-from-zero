"""Complete CPU training configurations; smoke evidence is at most a few updates."""
import argparse,random,functools
from pathlib import Path
import torch
from common import fresh,save,require,integer,file_sha
from worlds import read_bundle,crop
import tiny_model as tm
import checkpointing as cp
from runner import construct,objective,code_identity
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--stage',required=True,choices=['Encoder','AR','Latent','Flow','PVC']);p.add_argument('--mode');p.add_argument('--encoder-checkpoint');p.add_argument('--ar-checkpoint');p.add_argument('--latent-checkpoint');p.add_argument('--steps',type=int);p.add_argument('--stop-after',type=int);p.add_argument('--resume');p.add_argument('--batch',type=int,default=16);p.add_argument('--seed',type=int,default=143);p.add_argument('--frame-cap',type=int);p.add_argument('--dev-limit',type=int,default=112);p.add_argument('--voice',type=int,default=14);p.add_argument('--adapt-worlds',type=int,choices=[4,16,32],default=4);p.add_argument('--output',required=True);a=p.parse_args()
budgets={'Encoder':500,'AR':2000,'Latent':1000,'Flow':1000,'PVC':100};steps=a.steps if a.steps is not None else budgets[a.stage];require(integer(steps,1) and integer(a.batch,1,16) and integer(a.dev_limit,1,112),'Invalid training limits');require(a.frame_cap is None or integer(a.frame_cap,1,60),'Invalid crop');mode=a.mode or ('joint' if a.stage=='AR' else 'flow' if a.stage=='Latent' else 'default');require(mode in ({'AR':['joint','frozen','prompt'],'Latent':['plain','flow']}.get(a.stage,['default'])),'Mode incompatible withstage');torch.set_num_threads(1)
examples,refs,data_id=read_bundle(a.data);examples=[crop(e,a.frame_cap) for e in examples];train=[e for e in examples if e['split']=='train'];dev=[e for e in examples if e['split']=='dev'][:a.dev_limit]
if a.stage=='PVC':train=[e for e in examples if e['voice']==a.voice and e['sequence']<a.adapt_worlds//2];dev=[];require(len(train)==a.adapt_worlds,'Adaptation count mismatch')
if a.stage=='Encoder':dev=[] # Heldout speaker IDs are outside the12training classes.
model,fixed,dependencies=construct(a.stage,mode,a.seed,data_id,examples,a.encoder_checkpoint,a.ar_checkpoint,a.latent_checkpoint,a.voice);model.train();opt=tm.optimizer(model,1e-2 if a.stage=='PVC' else 3e-4)
context={'stage':a.stage,'mode':mode,'code_sha256':code_identity(),'dependencies':dependencies,'seed':a.seed,'planned_steps':steps,'batch':a.batch,'frame_cap':a.frame_cap,'dev_limit':a.dev_limit,'voice':a.voice if a.stage=='PVC' else None,'adapt_worlds':a.adapt_worlds if a.stage=='PVC' else None,'training_ids':[e['id'] for e in train],'dtype':'float32','device':'cpu','torch':str(torch.__version__)}
start=0
if a.resume:start=cp.restore(torch.load(a.resume,map_location='cpu',weights_only=True),model,opt,data_id,context)
end=steps if a.stop_after is None else min(steps,a.stop_after);require(integer(end,1) and start<end,'No new update requested');out=fresh(a.output)
@functools.lru_cache(None)
def order(epoch):return random.Random(a.seed+epoch).sample(range(len(train)),len(train))
def indices(step):return [order((step*a.batch+j)//len(train))[(step*a.batch+j)%len(train)] for j in range(a.batch)]
trace=[];evaluations=[]
for i in range(start,end):
    chosen=indices(i);b=tm.collate([train[j] for j in chosen],dtype=torch.float32);opt.zero_grad(set_to_none=True);loss=objective(model,b,a.stage,fixed,a.seed*100000+i);tm.backward(loss);tm.update(opt,model);trace.append({'step':i+1,'loss':float(loss.detach()),'world_ids':[train[j]['id'] for j in chosen],'reference_ids':[train[j]['reference']['id'] for j in chosen]})
    if dev and ((i+1)%100==0 or i+1==end):
        model.eval();values=[]
        with torch.no_grad():
            for j,e in enumerate(dev):values.append(float(objective(model,tm.collate([e],dtype=torch.float32),a.stage,fixed,700000+j)))
        evaluations.append({'step':i+1,'worlds':len(dev),'macro_mean_world_objective':sum(values)/len(values),'scope':'Teacher-forced developer objective;not natural speech quality'});model.train()
torch.save(cp.checkpoint(model,opt,end,data_id,context),out/'checkpoint.pt')
save(out/'training.json',{'context':context,'data_id':data_id,'stage':a.stage,'start_update':start,'end_update':end,'registered_run_complete':end==steps,'full_design_budget_reached':a.frame_cap is None and end==budgets[a.stage],'parameters':sum(p.numel() for p in model.parameters()),'trainable_parameters':sum(p.numel() for p in tm.trainable(model)),'weights_sha256':cp.state_sha(model),'checkpoint_sha256':file_sha(out/'checkpoint.pt'),'calls':dict(tm.CALLS),'trace':trace,'dev_evaluations':evaluations,'training_script_sha256':file_sha(__file__),'scope':'Original control-feature model;no human speech/real MiniMax weights'});print({'stage':a.stage,'mode':mode,'start':start,'end':end,'calls':tm.CALLS})
