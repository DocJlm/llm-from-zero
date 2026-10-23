"""Optional full CPU training route. Not invoked by the basic lab commands."""
from pathlib import Path
import argparse,random,platform
import torch
from common import read_lines,fresh,save,digest,file_sha,integer,require
from worlds import validate_dataset
import tiny_model as tm
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--output',required=True);p.add_argument('--steps',type=int,default=3000);p.add_argument('--batch',type=int,default=16);p.add_argument('--seed',type=int,default=141);p.add_argument('--stop-after',type=int);p.add_argument('--resume');a=p.parse_args()
require(integer(a.steps,1,1_000_000) and integer(a.batch,1,512) and integer(a.seed,0,1_000_000),'Invalid training configuration')
d=Path(a.data);worlds=read_lines(d/'worlds.jsonl');requests=read_lines(d/'requests.jsonl');validate_dataset(worlds,requests);data_id=digest({'worlds':worlds,'requests':requests});by_id={w['id']:w for w in worlds};train=[r for r in requests if r['split']=='train']
context={'kind':'training','seed':a.seed,'batch':a.batch,'planned_steps':a.steps,'dtype':'float32'};torch.set_num_threads(1);torch.manual_seed(a.seed);model=tm.TinyAV().float().train();opt=tm.optimizer(model);start=0
if a.resume:start=tm.restore(torch.load(a.resume,map_location='cpu',weights_only=True),model,opt,data_id,context)
end=a.steps if a.stop_after is None else a.stop_after;require(integer(end,start+1,a.steps),'stop-after must advance within the registered total steps')
out=fresh(a.output);trace=[];orders={}
for step in range(start,end):
    rows=[]
    for j in range(a.batch):
        epoch,pos=divmod(step*a.batch+j,len(train))
        if epoch not in orders:order=list(range(len(train)));random.Random(a.seed+epoch).shuffle(order);orders={epoch:order}
        request=train[orders[epoch][pos]];rows.append(tm.prepare(by_id[request['world_id']],request,a.seed*10_000_000+step*a.batch+j))
    batch=tm.collate(rows)
    batch={k:v.float() if v.is_floating_point() else v for k,v in batch.items()}
    opt.zero_grad(set_to_none=True);loss=tm.loss(model(batch),batch);tm.backward(loss);tm.update(opt,model)
    trace.append({'step':step+1,'loss':float(loss.detach()),'request_ids':[e['id'] for e in rows]})
checkpoint=tm.checkpoint(model,opt,end,data_id,context);torch.save(checkpoint,out/'checkpoint.pt')
save(out/'training.json',{'scope':'Actual optional tiny RGB/stereo-feature training,not H3 training or audio generation','context':context,'start_update':start,'end_update':end,'registered_training_complete':end==a.steps,'data_id':data_id,'trace':trace,'calls':dict(tm.COUNTERS),'checkpoint_sha256':file_sha(out/'checkpoint.pt'),'weights_sha256':tm.state_sha(model),'torch':torch.__version__,'python':platform.python_version(),'device':'cpu'})
print(f'Saved updates{start+1}..{end}; full registered route complete={end==a.steps}')
