"""Generate new discrete codes and feature vectors without supplying target codes/features."""
import argparse
from pathlib import Path
import torch
from common import fresh,save,require,integer,file_sha,read_lines
from worlds import validate_dataset,dataset_id
from rvq import validate_books
from common import load,digest
import tiny_model as tm
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--codebooks',required=True);p.add_argument('--ar-checkpoint',required=True);p.add_argument('--flow-checkpoint',required=True);p.add_argument('--world',type=int,default=0);p.add_argument('--frames',type=int,default=8);p.add_argument('--steps',type=int,default=10);p.add_argument('--seed',type=int,default=0);p.add_argument('--output',required=True);a=p.parse_args()
require(integer(a.world,0,191) and integer(a.frames,1,400) and integer(a.steps,1,1000),'Invalid sampling limits');ws=read_lines(Path(a.data)/'worlds.jsonl');rs=read_lines(Path(a.data)/'requests.jsonl');validate_dataset(ws,rs);identity=dataset_id(ws,rs);books=load(Path(a.codebooks)/'codebooks.json');validate_books(books['books']);require(books['data_id']==identity and books['codebook_id']==digest(books['books']),'Codebook identity mismatch');torch.set_num_threads(1)
ar_obj=torch.load(a.ar_checkpoint,map_location='cpu',weights_only=True);flow_obj=torch.load(a.flow_checkpoint,map_location='cpu',weights_only=True)
for obj,stage in [(ar_obj,'AR'),(flow_obj,'Flow')]:require(obj['context'].get('stage')==stage and obj['context'].get('codebook_id')==books['codebook_id'],'Checkpoint stage/codebook mismatch')
require(flow_obj['context']['ar_checkpoint_sha256']==file_sha(a.ar_checkpoint),'Flow was trained with another AR artifact')
ar=tm.HierarchicalAR().float();flow=tm.FeatureFlow(flow_obj['context']['mode']).float();tm.restore(ar_obj,ar,tm.optimizer(ar),identity,ar_obj['context']);tm.restore(flow_obj,flow,tm.optimizer(flow),identity,flow_obj['context']);ar.eval();flow.eval()
w=ws[a.world];codes,states=ar.sample(w['condition_tokens'],a.frames,torch.Generator().manual_seed(a.seed));valid=torch.ones(1,a.frames,dtype=torch.bool)
with torch.no_grad():
    if flow.config['mode']=='codes':states=ar.embeddings(torch.tensor([codes]))
    x=torch.randn(1,a.frames,8,generator=torch.Generator().manual_seed(a.seed+142000));trace=[]
    for i in range(a.steps):
        t=torch.tensor([i/a.steps]);x=x+flow(x,t,states,valid)/a.steps;trace.append({'step':i,'t':float(t.item())})
out=fresh(a.output);save(out/'sample.json',{'world_id':w['id'],'split':w['split'],'condition_tokens':w['condition_tokens'],'generated_frames':a.frames,'nominal_full_world_frames':len(w['features']),'codes':codes,'features':x[0].tolist(),'ar_updates':ar_obj['step'],'flow_updates':flow_obj['step'],'data_id':identity,'codebook_id':books['codebook_id'],'ar_checkpoint_sha256':file_sha(a.ar_checkpoint),'flow_checkpoint_sha256':file_sha(a.flow_checkpoint),'model_sha256':file_sha(Path(__file__).with_name('tiny_model.py')),'sample_code_sha256':file_sha(Path(__file__)),'seed':a.seed,'noise_seed':a.seed+142000,'flow_steps':a.steps,'trace':trace,'calls':dict(tm.CALLS),'target_codes_or_features_used_in_generation':False,'scope':'Fixed-length autoregressive teachingmodel andcontinuousfeature sample;no real Music3 or waveform decoder;no quality claim'});print(tm.CALLS)
