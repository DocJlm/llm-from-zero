import argparse
from pathlib import Path
import torch
from common import fresh,save,require,integer,file_sha
from worlds import read_bundle
from runner import load_model,code_identity
import checkpointing as cp
import tiny_model as tm
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--ar-checkpoint',required=True);p.add_argument('--latent-checkpoint');p.add_argument('--flow-checkpoint');p.add_argument('--pvc-checkpoint');p.add_argument('--world',type=int,default=0);p.add_argument('--frames',type=int);p.add_argument('--flow-steps',type=int,default=20);p.add_argument('--seed',type=int,default=143);p.add_argument('--output',required=True);a=p.parse_args();require(integer(a.world,0,1023) and integer(a.flow_steps,1,100),'Invalid sample arguments');torch.set_num_threads(1);examples,refs,data_id=read_bundle(a.data);e=examples[a.world];frames=len(e['features']) if a.frames is None else a.frames;require(integer(frames,1,len(e['features'])),'Invalid frame count')
ar,obj=load_model(a.ar_checkpoint,data_id,'AR');b=tm.collate([e],dtype=torch.float32);condition=None
if a.pvc_checkpoint:
    po=torch.load(a.pvc_checkpoint,map_location='cpu',weights_only=True);require(po['context']['stage']=='PVC' and po['context']['dependencies']['AR']==file_sha(a.ar_checkpoint) and po['config']['voice']==e['voice'] and po['context']['code_sha256']==code_identity(),'PVC identity mismatch');require(e['id'] not in po['context']['training_ids'],'Do not score adaptation training worlds as heldout')
    pv=tm.Adaptation(ar,torch.zeros(1,16),e['voice']).float();cp.restore(po,pv,tm.optimizer(pv,1e-2),data_id,po['context']);pv.eval();ar=pv.ar;condition=pv.embedding
ar.eval()
with torch.no_grad():generated,hidden=ar.sample(b,frames,condition)
mode='AR';deps={'AR':file_sha(a.ar_checkpoint)}
if bool(a.latent_checkpoint)!=bool(a.flow_checkpoint):raise ValueError('Latent andFlow checkpoints must be provided together')
if a.flow_checkpoint:
    latent,_=load_model(a.latent_checkpoint,data_id,'Latent');flow,fo=load_model(a.flow_checkpoint,data_id,'Flow');require(fo['context']['dependencies']=={'AR':file_sha(a.ar_checkpoint),'Latent':file_sha(a.latent_checkpoint)},'Flow parent mismatch');require(a.pvc_checkpoint is None,'PVC plusFlow conditioning shift requires a separate registered experiment')
    g=torch.Generator().manual_seed(a.seed);z=torch.randn(1,frames,4,generator=g)
    with torch.no_grad():
        for j in range(a.flow_steps):z=z+flow(z,torch.tensor([j/a.flow_steps]),hidden)/a.flow_steps
        generated=latent.decode(z)
    mode='AR+Flow';deps.update({'Latent':file_sha(a.latent_checkpoint),'Flow':file_sha(a.flow_checkpoint)})
if a.pvc_checkpoint:deps['PVC']=file_sha(a.pvc_checkpoint)
out=fresh(a.output);save(out/'sample.json',{'schema':1,'data_id':data_id,'world_id':e['id'],'reference_id':e['reference']['id'],'original_split':e['split'],'mode':mode,'dependencies':deps,'features':generated[0].tolist(),'frames':frames,'target_frames':len(e['features']),'feature_rate':25,'sample_rate':8000,'seed':a.seed,'flow_steps':a.flow_steps if a.flow_checkpoint else 0,'calls':dict(tm.CALLS),'target_features_used_in_generation':False,'code_sha256':code_identity(),'sample_script_sha256':file_sha(__file__),'scope':'Original program-control features,not natural speech'});print({'mode':mode,'frames':frames,'calls':tm.CALLS})
