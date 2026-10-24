"""Additional adopted-path checks; analytic callbacks, no neural model calls."""
from pathlib import Path
import ast,copy,enum,hashlib,json,math,types
import numpy as np
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-video-code-v1'
torch.set_num_threads(1);torch.manual_seed(811);loaded=[];checks=[]
def load(name,names,env,owner=None):
    p=C/name;tree=ast.parse(p.read_text(encoding='utf8'));pool=tree.body
    if owner:pool=next(n for n in pool if isinstance(n,ast.ClassDef) and n.name==owner).body
    selected=[n for n in pool if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names];assert {n.name for n in selected}==set(names)
    mod=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+copy.deepcopy(selected),type_ignores=[]);ast.fix_missing_locations(mod);env=dict(env);exec(compile(mod,str(p),'exec'),env)
    loaded.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'definitions':[{'name':n.name,'lines':[n.lineno,n.end_lineno]} for n in selected],'owner':owner,'bodies_unchanged':True});return env
def check(name,x):assert bool(x),name;checks.append(name)
path=load('i2v/hyvideo/diffusion/flow/path.py',['expand_t_like_x','ICPlan'],{'th':torch,'np':np})
env=load('i2v/hyvideo/diffusion/flow/transport.py',['ModelType','PathType','WeightType','SNRType','Transport'],{'enum':enum,'math':math,'np':np,'th':torch,'path':types.SimpleNamespace(ICPlan=path['ICPlan'],VPCPlan=None,GVPCPlan=None),'mean_flat':lambda x:x.mean(dim=tuple(range(1,x.ndim))),'PRECISION_TO_TYPE':{'fp32':torch.float32}})
factory=load('i2v/hyvideo/diffusion/__init__.py',['create_transport','load_denoiser'],env)
analytic_calls=0;observations=[]
for reverse in [True,False]:
    args=types.SimpleNamespace(denoise_type='flow',flow_path_type='linear',flow_predict_type='velocity',flow_loss_weight=None,flow_train_eps=None,flow_sample_eps=None,flow_snr_type='lognorm',flow_shift=7.,flow_reverse=reverse,embedded_cfg_scale=None,precision='fp32',i2v_condition_type='token_replace')
    den=factory['load_denoiser'](args)
    check(f'factory_threads_reverse_{reverse}',den.reverse==reverse and den.path_sampler.reverse==reverse)
    check(f'factory_threads_video_shift_{reverse}',den.video_shift==7.)
    data=torch.arange(12,dtype=torch.float32).reshape(2,2,3,1,1)/10
    first=torch.full((2,2,1,1,1),8.);seen={}
    def analytic(xt,t,**kwargs):
        global analytic_calls
        analytic_calls+=1;seen['first']=xt[:,:,:1].clone();seen['time']=t.clone()
        u=2*(xt-data)*(1 if reverse else -1)
        u[:,:,:1]=12345 # Deliberately wrong first-frame prediction; loss must exclude it.
        return {'x':u}
    pred,terms=den.training_losses(analytic,data,timestep=.5,i2v_mode=True,cond_latents=first,args=args)
    check(f'actual_training_replaces_first_{reverse}',torch.equal(seen['first'],first))
    check(f'actual_training_time_scale_{reverse}',torch.equal(seen['time'],torch.tensor([500.,500.])))
    check(f'actual_loss_excludes_first_frame_{reverse}',torch.allclose(terms['loss'],torch.zeros(2),atol=1e-12,rtol=0))
    check(f'actual_return_prediction_future_only_{reverse}',tuple(pred.shape)==(2,2,2,1,1))
    observations.append({'reverse':reverse,'loss':terms['loss'].tolist(),'prediction_shape':list(pred.shape),'callback':'analytic .5 interpolation derivative, first prediction deliberately wrong; not a neural model'})
mod=load('i2v/hyvideo/modules/modulate_layers.py',['modulate','apply_gate'],{'torch':torch})
x=torch.arange(20,dtype=torch.float32).reshape(1,5,4)
v=lambda z:torch.full((1,4),z)
y=mod['modulate'](x,shift=v(1),scale=v(.5),condition_type='token_replace',tr_shift=v(3),tr_scale=v(2),frist_frame_token_num=2)
check('actual_first_tokens_use_zero_time_modulation',torch.equal(y[:,:2],x[:,:2]*3+3))
check('actual_future_tokens_use_current_modulation',torch.equal(y[:,2:],x[:,2:]*1.5+1))
g=mod['apply_gate'](x,gate=v(.5),condition_type='token_replace',tr_gate=v(2),frist_frame_token_num=2)
check('actual_gates_split_first_tokens',torch.equal(g[:,:2],x[:,:2]*2) and torch.equal(g[:,2:],x[:,2:]*.5))
check('actual_no_modulation_is_identity',mod['modulate'](x) is x)
# Input records are original fictional metadata, not downloaded or generated videos.
fixture=D/'fixtures';fixture.mkdir(exist_ok=False)
values=[{'video_path':'/synthetic/a/boat.blue.mp4','raw_caption':{'long caption':'blue paper boat'}},{'video_path':'/synthetic/b/boat.green.mp4','raw_caption':{'long caption':'green paper boat'}}]
dataenv=load('i2v/hyvideo/hyvae_extract/dataset.py',['preprocess_url'],{'json':json},owner='VideoDataset')
ids=[]
for i,obj in enumerate(values):
    p=fixture/f'input-{i}.json';p.write_text(json.dumps(obj,indent=2)+'\n',encoding='utf8');ids.append(dataenv['preprocess_url'](None,str(p)))
check('actual_multidot_file_names_collide',ids[0]['videoid']==ids[1]['videoid']=='boat')
check('original_paths_still_distinct',ids[0]['video_path']!=ids[1]['video_path'])
out={'passed':True,'checks':len(checks),'check_names':checks,'training_observations':observations,'source_definitions':loaded,'analytic_callback_entries':analytic_calls,'new_neural_calls':0,'new_autograd_calls':0,'optimizer_steps':0,'cache_ID_observations':ids,'adapters':['unadopted GVP/VP classes are None and never selected','mean_flat is explicitly supplied as tensor mean over non-batch axes','only fp32 precision mapping supplied'],'full_training_or_video_execution':False}
with (D/'cpu-training-boundaries-v1.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
print({'passed':True,'checks':len(checks),'analytic_callback_entries':analytic_calls,'new_neural_calls':0})
