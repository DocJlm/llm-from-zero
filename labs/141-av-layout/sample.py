"""Optional tiny-grid sampling. Outputs feature values, not a real video or waveform."""
from pathlib import Path
import argparse
import torch
from common import read_lines,fresh,save,digest,integer,require,file_sha
from worlds import validate_dataset,MODES
from reference import sigma_grid
import tiny_model as tm
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--checkpoint',required=True);p.add_argument('--world',type=int,default=0);p.add_argument('--mode',choices=MODES,default='text');p.add_argument('--seed',type=int,default=0);p.add_argument('--grid-points',type=int,default=20);p.add_argument('--output',required=True);a=p.parse_args()
require(integer(a.world,0,191) and integer(a.seed,0,1_000_000),'Invalid world or seed');sv=sigma_grid(a.grid_points,12);sa=sigma_grid(a.grid_points,3)
d=Path(a.data);worlds=read_lines(d/'worlds.jsonl');requests=read_lines(d/'requests.jsonl');validate_dataset(worlds,requests);data_id=digest({'worlds':worlds,'requests':requests});world=worlds[a.world];request=next(r for r in requests if r['world_id']==world['id'] and r['mode']==a.mode)
torch.set_num_threads(1);obj=torch.load(a.checkpoint,map_location='cpu',weights_only=True);require(obj['context'].get('kind')=='training' and obj['context'].get('dtype')=='float32','Expected tiny training checkpoint')
model=tm.TinyAV().float().eval();tm.validate_checkpoint(obj,model,data_id,obj['context']);model.load_state_dict(obj['weights'])
example=tm.prepare(world,request,a.seed);batch=tm.collate([example]);batch={k:v.float() if v.is_floating_point() else v for k,v in batch.items()}
rng=torch.Generator().manual_seed(a.seed);vm=batch['video'];am=batch['audio'];batch['x'][vm]=torch.randn((int(vm.sum()),3),generator=rng);audio_rows=batch['x'][am].clone();audio_rows[:,:1]=torch.randn((int(am.sum()),1),generator=rng);batch['x'][am]=audio_rows
# Remove training-only targets before the model ever sees the sampling batch.
del batch['clean'];del batch['velocity']
fixed=~(vm|am);conditioning=batch['x'][fixed].clone();trace=[]
with torch.no_grad():
    for i in range(len(sv)-1):
        batch['t'][vm]=1-sv[i];batch['t'][am]=1-sa[i];batch['t'][batch['tags']==1]=1-sv[i]
        prediction=model(batch);batch['x'][vm]+=(sv[i]-sv[i+1])*prediction[vm]
        audio_rows=batch['x'][am].clone();audio_rows[:,:1]+=(sa[i]-sa[i+1])*prediction[am][:,:1];batch['x'][am]=audio_rows
        assert torch.equal(batch['x'][fixed],conditioning)
        trace.append({'step':i,'video_sigma':sv[i],'audio_sigma':sa[i],'conditioning_unchanged':True})
out=fresh(a.output);save(out/'sample.json',{'scope':'Tiny RGB-grid and stereo-event features only;not H3/generated media/perceptual evaluation','request_id':request['id'],'split':request['split'],'data_id':data_id,'checkpoint_sha256':file_sha(a.checkpoint),'sampling_script_sha256':file_sha(__file__),'model_script_sha256':file_sha(Path(__file__).with_name('tiny_model.py')),'checkpoint_training_updates':obj['step'],'seed':a.seed,'grid_points':a.grid_points,'model_calls':tm.COUNTERS['forward'],'trace':trace,'video_shape':[8,4,4,3],'video':batch['x'][vm].flatten().tolist(),'audio_shape':[2,8,1],'audio':batch['x'][am][:,0].flatten().tolist(),'target_values_not_used_in_sampling_updates':True});print(f'Sampled features in{tm.COUNTERS["forward"]}model calls')
