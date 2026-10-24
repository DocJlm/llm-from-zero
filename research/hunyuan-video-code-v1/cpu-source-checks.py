"""Bounded CPU checks of selected, unmodified upstream AST definitions.

No upstream package initialization, CUDA attention, encoder, VAE or full model is
executed. Missing diffusers/einops are NOT installed. Scheduler base/config/output
adapters below supply only attributes needed by tested methods; this is not a
diffusers compatibility test. Neural calls are tiny fresh PatchEmbed components.
"""
from pathlib import Path
import ast,collections.abc,contextlib,copy,dataclasses,functools,hashlib,inspect,itertools,json,math,sys,types
import numpy as np
import torch
from torch import nn
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-video-code-v1'
torch.set_num_threads(1);torch.manual_seed(317)
loaded=[];checks=[];observations={};counts={'PatchEmbed_entries':0,'PatchEmbed_successes':0,'autograd_calls':0,'optimizer_updates':0,'full_models':0,'GPU_kernels':0}

def load(name,names,env,owner=None):
    p=C/name;tree=ast.parse(p.read_text(encoding='utf8'));pool=tree.body
    if owner:pool=next(n for n in pool if isinstance(n,ast.ClassDef) and n.name==owner).body
    selected=[n for n in pool if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
    assert {n.name for n in selected}==set(names),(name,names)
    module=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+copy.deepcopy(selected),type_ignores=[])
    ast.fix_missing_locations(module);env=dict(env);exec(compile(module,str(p),'exec'),env)
    loaded.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'definitions':[{'name':n.name,'lines':[n.lineno,n.end_lineno]} for n in selected],'owner':owner,'function_bodies_unchanged':True,'module_imports_not_executed':True})
    return env
def check(name,truth):
    assert bool(truth),name
    checks.append(name)
def close(a,b):return torch.allclose(a,b,rtol=1e-5,atol=1e-6)

# Exact tensor mask functions, no rearrange or attention kernel needed.
ssta='video15/hyvideo/models/transformers/modules/ssta_attention.py'
mask=load(ssta,['get_tile_t_h_w','importance_sampling','similarity_sampling','create_moba_3d_mask','create_sta_3d_mask_optimize','create_sta_3d_mask','create_ssta_3d_mask'],{'torch':torch,'np':np,'lru_cache':functools.lru_cache})
q=torch.randn(1,2,12,4);k=torch.randn(1,2,12,4)
kw=dict(canvas_thw=(1,3,4),topk=2,tile_thw=(1,1,1),kernel_thw=(1,3,3),lambda_=.7,mask_share_within_head=False,sampling_type='importance')
local=mask['create_sta_3d_mask'](kw['canvas_thw'],kw['tile_thw'],kw['kernel_thw'])
dynamic=mask['create_moba_3d_mask'](q,k,**kw)
combined=mask['create_ssta_3d_mask'](q,k,**kw)
check('actual_SSTA_equals_union',torch.equal(combined,local.unsqueeze(0)|dynamic))
check('actual_SSTA_differs_from_paper_intersection',not torch.equal(combined,local.unsqueeze(0)&dynamic))
check('all_local_windows_retained',torch.all(combined[:,local]))
check('dynamic_two_per_query',torch.all(dynamic.sum(-1)==2))
check('edge_window_shifts_inward',local[0].sum()==9 and torch.equal(local[0],local[4]))
check('window_self_always_available',torch.all(torch.diag(local)))
check('flatten_tile_id_axes',mask['get_tile_t_h_w'](11,(1,3,4))==(0,2,3))
with_text=mask['create_ssta_3d_mask'](q,k,**kw,text_block_num=3,text_mask=torch.tensor([1,0,0]))
check('text_tail_shape',tuple(with_text.shape)==(2,15,15))
check('valid_text_block_visible',with_text[:,:13,12].all() and with_text[:,12,:13].all())
check('invalid_text_only_self',with_text[:,13,:13].sum()==0 and with_text[:,13,13].all() and not with_text[:,13,14].any())
check('text_padding_never_read_by_valid_query',not with_text[:,:13,13:].any())
shared=mask['create_ssta_3d_mask'](q,k,**{**kw,'mask_share_within_head':True})
check('head_sharing_mask_shape',tuple(shared.shape)==(1,12,12))
allk=mask['create_moba_3d_mask'](q,k,**{**kw,'topk':99})
check('topk_clamped_to_available_blocks',allk.all())
try:mask['importance_sampling'](q,k,2,threshold=.1)
except NotImplementedError:check('importance_positive_threshold_rejected',True)
else:raise AssertionError('threshold unexpectedly accepted')
# Independent scalar cosine oracle; avoid ties so index order is immaterial.
smallq=torch.tensor([[[[1.,.2],[.1,1.]]]])
smallk=torch.tensor([[[[1.,0.],[.9,.1],[0.,1.],[-.4,.2]]]])
def cosine(a,b):return sum(x*y for x,y in zip(a,b))/(math.sqrt(sum(x*x for x in a))*math.sqrt(sum(x*x for x in b)))
expected=[]
kk=smallk[0,0].tolist()
for query in smallq[0,0].tolist():
    scores=[]
    for j,key in enumerate(kk):
        red=sum((cosine(other,key)+1)/2 for z,other in enumerate(kk) if z!=j)/(len(kk)-1)
        scores.append(.7*(cosine(query,key)+1)/2-.3*red)
    expected.append(set(sorted(range(len(kk)),key=lambda j:scores[j],reverse=True)[:2]))
actual=mask['importance_sampling'](smallq,smallk,2,lambda_=.7)[0,0].tolist()
check('actual_importance_matches_scalar_K_block_oracle',all(set(a)==e for a,e in zip(actual,expected)))
captured=[]
def profiler(frame,event,arg):
    if event=='return' and frame.f_code is mask['importance_sampling'].__code__:
        value=frame.f_locals['importance_scores'];captured.append({'shape':list(value.shape),'nonfinite':int((~torch.isfinite(value)).sum()),'total':value.numel()})
previous=sys.getprofile();sys.setprofile(profiler)
try:
    mask['importance_sampling'](torch.ones(1,1,1,2),torch.ones(1,1,1,2),1)
    mask['importance_sampling'](torch.zeros(1,1,2,2),torch.ones(1,1,2,2),1)
finally:sys.setprofile(previous)
check('actual_single_block_redundancy_nonfinite_observed',captured[0]['nonfinite']==1)
check('actual_zero_query_normalization_nonfinite_observed',captured[1]['nonfinite']==4)
observations['SSTA']={'union_true_count':int(combined.sum()),'intersection_true_count':int((local.unsqueeze(0)&dynamic).sum()),'boundary_scores':captured,'kernel_executed':False,'note':'NaN boundary observations retained, not repaired upstream or claimed to affect all released inputs.'}

# Scheduler exact class definitions with transparent configuration/base adapters.
class SchedulerBase:pass
class ConfigBase:pass
class OutputBase:pass
def register_to_config(fn):
    @functools.wraps(fn)
    def wrapped(self,*args,**kwargs):
        bound=inspect.signature(fn).bind(self,*args,**kwargs);bound.apply_defaults();self.config=types.SimpleNamespace(**{k:v for k,v in bound.arguments.items() if k!='self'});return fn(self,*args,**kwargs)
    return wrapped
schedule_results=[]
for rel in ['video/hyvideo/diffusion/schedulers/scheduling_flow_match_discrete.py','video15/hyvideo/schedulers/scheduling_flow_match_discrete.py']:
    env=load(rel,['FlowMatchDiscreteSchedulerOutput','FlowMatchDiscreteScheduler'],{'torch':torch,'np':np,'math':math,'dataclass':dataclasses.dataclass,'BaseOutput':OutputBase,'SchedulerMixin':SchedulerBase,'ConfigMixin':ConfigBase,'register_to_config':register_to_config})
    cls=env['FlowMatchDiscreteScheduler'];scheduler=cls(shift=7,reverse=True);scheduler.set_timesteps(5,device='cpu')
    check(rel+':Q_plus_one_boundaries',len(scheduler.sigmas)==6 and len(scheduler.timesteps)==5)
    check(rel+':noise_start_data_end',scheduler.sigmas[0]==1 and scheduler.sigmas[-1]==0)
    check(rel+':strictly_descending',torch.all(torch.diff(scheduler.sigmas)<0))
    x=torch.full((2,3),3.,dtype=torch.float16);trajectory=[]
    for t in scheduler.timesteps:
        x=scheduler.step(torch.full_like(x,2),t,x,return_dict=False)[0];trajectory.append(x.clone())
    check(rel+':analytic_velocity_arrives_at_data',close(x,torch.ones_like(x)))
    check(rel+':scheduler_returns_float32',x.dtype==torch.float32)
    resumed=cls(shift=7,reverse=True);resumed.set_timesteps(5,device='cpu');resumed.set_begin_index(2);xr=trajectory[1].clone()
    for t in resumed.timesteps[2:]:xr=resumed.step(torch.full_like(xr,2),t,xr,return_dict=False)[0]
    check(rel+':selected_state_resume',torch.equal(xr,x))
    resumed.set_timesteps(5);check(rel+':begin_index_persists_on_reuse',resumed.begin_index==2 and resumed.step_index is None)
    try:resumed.step(torch.ones(2,3),0,torch.ones(2,3))
    except ValueError:check(rel+':integer_index_rejected',True)
    else:raise AssertionError('integer accepted')
    forward=cls(shift=7,reverse=False);forward.set_timesteps(5);xf=torch.full((1,),3.)
    for t in forward.timesteps:xf=forward.step(torch.full_like(xf,-2),t,xf,return_dict=False)[0]
    check(rel+':forward_coordinate_sign',close(xf,torch.ones_like(xf)))
    schedule_results.append({'path':rel,'sigmas':scheduler.sigmas.tolist(),'model_timesteps':scheduler.timesteps.tolist(),'model_field':'explicit constant analytic velocity, no neural model'})
observations['schedulers']=schedule_results
pathenv=load('i2v/hyvideo/diffusion/flow/path.py',['expand_t_like_x','ICPlan'],{'th':torch,'np':np})
noise=torch.tensor([[3.],[3.],[3.]]);data=torch.ones_like(noise);times=torch.tensor([0.,.5,1.])
_,pathx,velocity=pathenv['ICPlan'](reverse=True).plan(times,noise,data)
check('actual_ICPlan_reverse_path',torch.equal(pathx[:,0],torch.tensor([1.,2.,3.])))
check('actual_ICPlan_reverse_velocity_noise_minus_data',torch.equal(velocity,noise-data))
_,normalx,normalv=pathenv['ICPlan'](reverse=False).plan(times,noise,data)
check('actual_ICPlan_normal_velocity_sign',torch.equal(normalv,-velocity) and torch.equal(normalx,pathx.flip(0)))

# Condition preparation methods run as exact functions on an explicit CPU context.
utils=load('video15/hyvideo/utils/multitask_utils.py',['merge_tensor_by_mask'],{'torch':torch})
pipe='video15/hyvideo/pipelines/hunyuan_video_pipeline.py'
cond=load(pipe,['_prepare_cond_latents','get_task_mask','get_latent_size','get_transformer_version'],{'torch':torch,'merge_tensor_by_mask':utils['merge_tensor_by_mask']},owner='HunyuanVideo_1_5_Pipeline')
self=types.SimpleNamespace(vae_spatial_compression_ratio=16,vae_temporal_compression_ratio=4,execution_device=torch.device('cpu'))
latents=torch.randn(1,32,3,2,2);first=torch.randn(1,32,1,2,2)
i2v=cond['_prepare_cond_latents'](self,'i2v',first,latents,cond['get_task_mask'](self,'i2v',3))
t2v=cond['_prepare_cond_latents'](self,'t2v',None,latents,cond['get_task_mask'](self,'t2v',3))
check('I2V_condition_33_channels',tuple(i2v.shape)==(1,33,3,2,2))
check('I2V_first_frame_values_preserved',torch.equal(i2v[:,:32,:1],first))
check('I2V_future_condition_zero',not i2v[:,:,1:].any())
check('I2V_mask_first_one',torch.all(i2v[:,32,0]==1))
check('T2V_condition_all_zero',not t2v.any())
check('base_concatenated_channels_65',torch.cat([latents,i2v],1).shape[1]==65)
check('actual_latent_size_121',cond['get_latent_size'](self,121,720,1280)==(31,45,80))
check('actual_latent_size_nonconforming_floors',cond['get_latent_size'](self,120,720,1280)==(30,45,80))
version=cond['get_transformer_version']
check('sparse_version_adds_CFG_distilled',version('720p','i2v',sparse_attn=True)=='720p_i2v_distilled_sparse')
check('step_flag_has_precedence_in_name',version('480p','i2v',step_distilled=True,sparse_attn=True)=='480p_i2v_step_distilled')
sr=load('video15/hyvideo/pipelines/hunyuan_video_sr_pipeline.py',['expand_dims'],{'torch':torch})
sr=load('video15/hyvideo/pipelines/hunyuan_video_sr_pipeline.py',['_prepare_lq_cond_latents','add_noise_to_lq'],{**sr,'torch':torch},owner='HunyuanVideo_1_5_SR_Pipeline')
lq=sr['_prepare_lq_cond_latents'](self,latents)
check('LQ_33_channels_all_time_mask',lq.shape[1]==33 and torch.all(lq[:,32]==1))
check('SR_total_98_channels',torch.cat([latents,i2v,lq],1).shape[1]==98)
torch.manual_seed(901);global_state=torch.get_rng_state().clone();g=torch.Generator().manual_seed(7)
a=sr['add_noise_to_lq'](self,latents);g.manual_seed(7);b=sr['add_noise_to_lq'](self,latents)
check('LQ_noise_unaffected_by_private_generator_reset',not torch.equal(a,b))
torch.set_rng_state(global_state);restored=sr['add_noise_to_lq'](self,latents)
check('LQ_noise_restored_with_global_CPU_RNG',torch.equal(a,restored))
observations['conditions']={'base_channels':65,'SR_channels':98,'SR_noise_generator':'global torch CPU RNG in this bounded call; full CUDA pipeline not executed','nonconforming_frame_size':'get_latent_size floors; callers/dataset must enforce chosen 4n+1 contract'}

# Real tiny Conv3d PatchEmbed; no pretrained weights, optimizer or full model.
common=load('video15/hyvideo/commons/__init__.py',['_ntuple'],{'collections':collections,'repeat':itertools.repeat})
emb=load('video15/hyvideo/models/transformers/modules/embed_layers.py',['PatchEmbed'],{'torch':torch,'nn':nn,'to_2tuple':common['_ntuple'](2)})
model=emb['PatchEmbed'](patch_size=[1,1,1],in_chans=32,embed_dim=4,concat_condition=True)
def hook(*_):counts['PatchEmbed_entries']+=1
model.register_forward_pre_hook(hook)
def forward(m,x):
    y=m(x);counts['PatchEmbed_successes']+=1;return y
inp=torch.cat([latents,i2v],1).detach().requires_grad_();changed=inp.detach().clone();changed[:,32]+=1
y=forward(model,inp);y2=forward(model,changed)
check('real_PatchEmbed_input_channels_65',model.proj.in_channels==65)
check('real_PatchEmbed_output_grid',tuple(y.shape)==(1,12,4))
check('real_PatchEmbed_zero_initialized_condition',torch.equal(y,y2))
y.sum().backward();counts['autograd_calls']+=1
check('real_PatchEmbed_condition_weight_gradient_nonzero',torch.count_nonzero(model.proj.weight.grad[:,32:])>0)
check('real_PatchEmbed_initial_condition_input_gradient_zero',not inp.grad[:,32:].any())
with torch.no_grad():model.proj.weight[:,32].fill_(.125)
y3=forward(model,inp.detach());y4=forward(model,changed)
check('controlled_condition_weight_perturbation_is_visible',close(y4-y3,torch.full_like(y3,.125)))
sr_model=emb['PatchEmbed'](patch_size=[1,1,1],in_chans=98,embed_dim=4,concat_condition=False);sr_model.register_forward_pre_hook(hook)
sr_y=forward(sr_model,torch.cat([latents,i2v,lq],1))
check('real_SR_PatchEmbed_98_no_double_concat',sr_model.proj.in_channels==98 and tuple(sr_y.shape)==(1,12,4))
try:forward(model,torch.zeros(1,32,3,2,2))
except RuntimeError:check('real_PatchEmbed_missing_condition_rejected',True)
else:raise AssertionError('wrong channel count accepted')
observations['neural']={'base_parameters':sum(p.numel() for p in model.parameters()),'SR_parameters':sum(p.numel() for p in sr_model.parameters()),'manual_fixture_perturbation':'one condition-channel weight filled .125 after initial zero and gradient checks; not a learned result','weights_saved':False,**counts}
out={'passed':True,'checks':len(checks),'check_names':checks,'observations':observations,'source_definitions':loaded,'environment':{'python':sys.version,'torch':torch.__version__,'numpy':np.__version__,'threads':torch.get_num_threads()},'missing_dependencies_not_installed':['diffusers','einops'],'scheduler_adapters':['two empty base classes','signature-backed SimpleNamespace config decorator','empty output base for dataclass'],'upstream_function_bodies_changed':False,'full_framework_compatibility_verified':False,'GPU_or_full_video_execution':False,'new_neural_accounting':counts}
with (D/'cpu-source-checks-v1.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
print({'passed':True,'checks':len(checks),**counts})
