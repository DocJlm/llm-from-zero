"""Optional complete CPU training entry; supplied smoke runs are deliberately short."""
from pathlib import Path
import argparse,random,functools
import torch
from common import fresh,save,require,integer,file_sha
from bundle import read_bundle,crop
import tiny_model as tm
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--codebooks',required=True);p.add_argument('--stage',choices=['AR','Flow'],required=True);p.add_argument('--ar-checkpoint');p.add_argument('--mode',choices=['hidden','mean','codes'],default='hidden');p.add_argument('--steps',type=int);p.add_argument('--batch',type=int,default=8);p.add_argument('--seed',type=int,default=142);p.add_argument('--frame-cap',type=int);p.add_argument('--dev-limit',type=int,default=32);p.add_argument('--stop-after',type=int);p.add_argument('--resume');p.add_argument('--output',required=True);a=p.parse_args()
steps=a.steps if a.steps is not None else (2000 if a.stage=='AR' else 1000);require(integer(steps,1) and integer(a.batch,1,16) and integer(a.dev_limit,1,32) and (a.frame_cap is None or integer(a.frame_cap,2,400)),'Invalid training limits');out=fresh(a.output)
ws,examples,books,data_id=read_bundle(a.data,a.codebooks);train=[crop(e,frames=a.frame_cap) for e in examples if e['split']=='train'];dev=[crop(e,frames=a.frame_cap) for e in examples if e['split']=='dev'][:a.dev_limit];torch.set_num_threads(1)
fixed_ar=None;ar_hash=None
if a.stage=='Flow':
    require(a.ar_checkpoint is not None,'Flow requires a fixedAR checkpoint');obj=torch.load(a.ar_checkpoint,map_location='cpu',weights_only=True);require(obj['context'].get('stage')=='AR' and obj['context'].get('codebook_id')==books['codebook_id'],'AR checkpoint identity mismatch');fixed_ar=tm.HierarchicalAR().float();tm.restore(obj,fixed_ar,tm.optimizer(fixed_ar),data_id,obj['context']);fixed_ar.eval().requires_grad_(False);ar_hash=file_sha(a.ar_checkpoint)
torch.manual_seed(a.seed);model=(tm.HierarchicalAR() if a.stage=='AR' else tm.FeatureFlow(a.mode)).float().train();opt=tm.optimizer(model)
context={'kind':'training','stage':a.stage,'mode':a.mode,'codebook_id':books['codebook_id'],'ar_checkpoint_sha256':ar_hash,'seed':a.seed,'batch':a.batch,'planned_steps':steps,'frame_cap':a.frame_cap,'dev_limit':a.dev_limit,'dtype':'float32','device':'cpu'}
start=0
if a.resume:start=tm.restore(torch.load(a.resume,map_location='cpu',weights_only=True),model,opt,data_id,context)
end=steps if a.stop_after is None else min(steps,a.stop_after);require(start<end,'No new update requested')
@functools.lru_cache(None)
def order(epoch):return random.Random(a.seed+epoch).sample(range(128),128)
def indices(step):return [order((step*a.batch+j)//128)[(step*a.batch+j)%128] for j in range(a.batch)]
def conditions(batch):
    with torch.no_grad():return fixed_ar.embeddings(batch['codes']) if a.mode=='codes' else fixed_ar(batch)[1]
def objective(batch,step):
    if a.stage=='AR':return tm.ar_loss(model(batch)[0],batch)
    x,t,target=tm.flow_example(batch,a.seed*100000+step);return tm.flow_loss(model(x,t,conditions(batch),batch['valid']),target,batch['valid'])
trace=[];evaluations=[]
for i in range(start,end):
    selected=indices(i);b=tm.collate([train[j] for j in selected],dtype=torch.float32);opt.zero_grad(set_to_none=True);value=objective(b,i);tm.backward(value);tm.update(opt,model);trace.append({'step':i+1,'loss':float(value.detach()),'world_ids':[train[j]['id'] for j in selected]})
    if (i+1)%100==0 or i+1==end:
        model.eval();scores=[]
        with torch.no_grad():
            for j,e in enumerate(dev):scores.append(float(objective(tm.collate([e],dtype=torch.float32),100000+j)))
        evaluations.append({'step':i+1,'kind':'teacher-forced developer objective;not generated music quality','worlds':len(dev),'frame_cap':a.frame_cap,'macro_mean_world_loss':sum(scores)/len(scores)});model.train()
torch.save(tm.checkpoint(model,opt,end,data_id,context),out/'checkpoint.pt')
save(out/'training.json',{'source_sha256':{n:file_sha(Path(__file__).with_name(n)) for n in ['train.py','tiny_model.py','bundle.py','rvq.py','worlds.py','common.py']},'stage':a.stage,'start_update':start,'end_update':end,'context':context,'data_id':data_id,'codebook_id':books['codebook_id'],'parameters':sum(p.numel() for p in model.parameters()),'weights_sha256':tm.state_sha(model),'checkpoint_sha256':file_sha(out/'checkpoint.pt'),'calls':dict(tm.CALLS),'trace':trace,'dev_evaluations':evaluations,'registered_run_complete':end==steps,'full_design_budget_reached':a.frame_cap is None and end==(2000 if a.stage=='AR' else 1000),'scope':'CPU teachingmodel only;ARfixed length andnumericconditions;Flow features withteacher-forced AR conditioning','torch':torch.__version__});print({'stage':a.stage,'start':start,'end':end,'calls':tm.CALLS})
