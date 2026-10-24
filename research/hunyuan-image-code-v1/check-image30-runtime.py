from pathlib import Path
from types import SimpleNamespace
from typing import *
from copy import deepcopy
import json,runpy,math,ast
import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers.configuration_utils import PretrainedConfig
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
helper=runpy.run_path(str(D/'source_tools.py'));load=helper['load_top'];methods=helper['load_methods']
torch.set_num_threads(1);torch.manual_seed(933)
record=[];checks=[];details={};calls={'Image3_attention_forward':0,'Image3_gate_forward':0,'transparent_generate_driver':0,'autograd_calls':0,'optimizer_steps':0,'full_model_MoE_VAE_forward':0,'GPU':0}
def check(n,v):assert v,n;checks.append(n)
def close(n,a,b,tol=3e-6):
    err=float((a-b).detach().abs().max());check(n,torch.allclose(a,b,atol=tol,rtol=tol));return err
model='image30/hunyuan_image_3/modeling_hunyuan_image_3.py'
config='image30/hunyuan_image_3/configuration_hunyuan_image_3.py'
pipeline='image30/hunyuan_image_3/hunyuan_image_3_pipeline.py'
env={**globals(),'Tensor':torch.Tensor,'Cache':object,'GenerationConfig':object,'ModelOutput':object,'LogitsProcessorList':list,'StoppingCriteriaList':list,'FlowMatchDiscreteSchedulerOutput':SimpleNamespace}
load(config,['HunyuanImage3Config'],env,record)
Config=env['HunyuanImage3Config']
resolved=[]
for name in ['HunyuanImage-3.0','HunyuanImage-3.0-Instruct','HunyuanImage-3.0-Instruct-Distil']:
    data=json.loads((R/'.references/hunyuan-image-primary-v1/hf'/name/'config.json').read_bytes())
    cfg=Config(**data)
    check(name+'_missing_patch_field_uses_actual_default', 'patch_size' not in data and cfg.patch_size==1)
    check(name+'_missing_MoE_impl_uses_eager', 'moe_impl' not in data and cfg.moe_impl=='eager')
    resolved.append({'name':name,'model_version':cfg.model_version,'patch_size':cfg.patch_size,'patch_embed_hidden_dim':cfg.patch_embed_hidden_dim,'moe_impl':cfg.moe_impl,'cond_token_attn_type':cfg.cond_token_attn_type,'vit_max_patches':cfg.vit_processor['max_num_patches']})
details['config_resolution']={'rows':resolved,'scope':'Actual config class on fixed JSON, no model or HF auto_map execution.'}
load(model,['_to_tuple','get_meshgrid_nd','build_2d_rope','build_batch_2d_rope','rotate_half','apply_rotary_pos_emb','repeat_kv','HunyuanRMSNorm','HunyuanImage3SDPAAttention','topkgating','HunyuanTopKGate','default'],env,record)
# Actual 2-D position construction: text remains 1-D; half positions are truncated.
cos,sin,pos=env['build_2d_rope'](10,8,[(slice(2,8),(2,3))],device='cpu',return_all_pos=True)
check('2D_position_grid_with_half_shift_truncation',pos[:,0].tolist()==[[0,0],[1,1],[4,3],[4,4],[4,5],[5,3],[5,4],[5,5],[8,8],[9,9]])
cos1,sin1=env['build_2d_rope'](10,8,[],device='cpu')
freq=1/(10000**(torch.arange(0,8,2).float()/8))
phase=torch.outer(torch.arange(10).float(),freq).repeat(1,2)
close('text_only_RoPE_matches_1D_frequency_order_cos',cos1,phase.cos())
close('text_only_RoPE_matches_1D_frequency_order_sin',sin1,phase.sin())
close('text_before_image_unchanged',cos[:2],cos1[:2])
close('text_after_image_unchanged',cos[8:],cos1[8:])
details['positions']={'coordinates':pos[:,0].tolist(),'scope':'Actual scalar RoPE helpers; half-integer image offset is truncated by .long(), not treated as a continuous coordinate.'}
# Genuine tiny GQA component, with actual static-cache update method.
methods(model,'HunyuanStaticCache',['update'],'CacheHarness',env,record)
CacheHarness=env['CacheHarness']
packing=json.loads((D/'image30-packing-v1.json').read_bytes());assert packing['passed']
mask=torch.tensor(packing['details']['packing']['full_mask'],dtype=torch.bool)[None,None]
selected=torch.tensor(packing['details']['packing']['next_queries'],dtype=torch.long)
S=mask.shape[-1]
cfg=Config(hidden_size=16,num_attention_heads=4,num_key_value_heads=2,attention_head_dim=4,max_position_embeddings=64,use_qk_norm=True,rope_scaling={'type':'custom'},attention_bias=True,rms_norm_eps=1e-6)
attention=env['HunyuanImage3SDPAAttention'](cfg,0).eval()
with torch.no_grad():
    attention.query_layernorm.weight.copy_(torch.tensor([.8,1.1,1.3,.7]))
    attention.key_layernorm.weight.copy_(torch.tensor([1.2,.6,.9,1.4]))
rope=env['build_batch_2d_rope'](S,4,[[(slice(7,11),(2,2)),(slice(12,14),(1,2)),(slice(22,26),(2,2))]],device='cpu')
x=torch.randn(1,S,16)
cache=CacheHarness();cache.dynamic=False;cache.layers=[SimpleNamespace(keys=torch.zeros(1,2,S,4),values=torch.zeros(1,2,S,4))]
before=attention(x,attention_mask=mask,position_ids=torch.arange(S)[None],past_key_value=cache,custom_pos_emb=rope)[0];calls['Image3_attention_forward']+=1
saved_k=cache.layers[0].keys.clone();saved_v=cache.layers[0].values.clone()
x2=x.clone();x2[:,selected[0]]+=torch.randn(1,len(selected[0]),16)*.2
fresh=attention(x2,attention_mask=mask,custom_pos_emb=rope)[0];calls['Image3_attention_forward']+=1
reduced=attention(x2[:,selected[0]],attention_mask=mask[:,:,selected[0],:],position_ids=selected,past_key_value=cache,custom_pos_emb=(rope[0][:,selected[0]],rope[1][:,selected[0]]))[0];calls['Image3_attention_forward']+=1
cache_error=close('cached_Gen_queries_match_full_recompute',reduced,fresh[:,selected[0]])
check('prefix_KV_preserved',torch.equal(saved_k[:,:,:19],cache.layers[0].keys[:,:,:19]) and torch.equal(saved_v[:,:,:19],cache.layers[0].values[:,:,:19]))
check('dynamic_Gen_KV_overwritten',not torch.equal(saved_k[:,:,selected[0]],cache.layers[0].keys[:,:,selected[0]]))
check('cache_capacity_not_extended',list(cache.layers[0].keys.shape)==[1,2,S,4])
# Independent GQA oracle with explicit KV-group unpacking and post-RoPE RMS.
qkv=F.linear(x,attention.qkv_proj.weight,attention.qkv_proj.bias)
group=qkv.reshape(1,S,2,4,4)
queries=torch.stack([group[:,:,g,q] for g in range(2) for q in range(2)],dim=1)
keys=torch.stack([group[:,:,g,2] for g in range(2)],dim=1)
values=torch.stack([group[:,:,g,3] for g in range(2)],dim=1)
def manual_rope(a):
    left,right=a.chunk(2,dim=-1)
    return a*rope[0][:,None]+torch.cat([-right,left],-1)*rope[1][:,None]
def rms(a,w):return a*torch.rsqrt(a.square().mean(-1,keepdim=True)+1e-6)*w
queries=rms(manual_rope(queries),attention.query_layernorm.weight)
keys=rms(manual_rope(keys),attention.key_layernorm.weight).repeat_interleave(2,dim=1)
values=values.repeat_interleave(2,dim=1)
scores=(queries@keys.transpose(-2,-1))/2
scores=scores.masked_fill(~mask,-float('inf'));weights=scores.softmax(-1)
oracle=F.linear((weights@values).transpose(1,2).reshape(1,S,16),attention.o_proj.weight,attention.o_proj.bias)
oracle_error=close('grouped_QKV_and_post_RoPE_RMS_oracle',before,oracle)
details['attention_cache']={'full_sequence_tokens':S,'updated_query_tokens':len(selected[0]),'cache_shape':[1,2,S,4],'cached_vs_fresh_max_abs':cache_error,'independent_oracle_max_abs':oracle_error,'scope':'One real small attention layer with source update method and preallocated tensor storage fixture. Not a full decoder/checkpoint or native transformers StaticCache compatibility test.'}
# Gate call sites use easy in both actual MoE branches; compare settings there.
gcfg=Config(hidden_size=8,num_attention_heads=2,num_experts=4,moe_topk=2)
gate=env['HunyuanTopKGate'](gcfg,0);h=torch.randn(1,6,8)
gate.drop_tokens=False;a=gate(h,topk_impl='easy');calls['Image3_gate_forward']+=1
gate.drop_tokens=True;b=gate(h,topk_impl='easy');calls['Image3_gate_forward']+=1
check('easy_gate_ignores_drop_tokens_setting',torch.equal(a[0],b[0]) and torch.equal(a[1],b[1]))
check('easy_gate_keeps_two_normalized_experts',a[1].shape==(6,2) and torch.allclose(a[0].sum(-1),torch.ones(6)))
p,row,tree=helper['parsed'](model)
moe=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='HunyuanMoE')
forward=next(x for x in moe.body if isinstance(x,ast.FunctionDef) and x.name=='forward')
call_modes=[next(k.value.value for k in n.keywords if k.arg=='topk_impl') for n in ast.walk(forward) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='gate']
check('both_MoE_forward_branches_call_easy',call_modes==['easy','easy'])
logits=torch.tensor([[4.,3.,0.,-1.]]*6)
normal=env['topkgating'](logits,2,drop_tokens=False)
dropped=env['topkgating'](logits,2,drop_tokens=True)
check('unused_default_capacity_branch_can_drop',int(normal[2].sum())==12 and int(dropped[2].sum())==6)
details['gate']={'actual_forward_call_modes':call_modes,'easy_drop_setting_equal':True,'alternate_default_kept_assignments':[int(normal[2].sum()),int(dropped[2].sum())],'scope':'Actual small gate twice; default topkgating separately illustrated. Full MoE with CUDA/FlashInfer not executed.'}
# Actual Euler methods with explicit synthetic config/state instead of diffusers mixins.
methods(pipeline,'FlowMatchDiscreteScheduler',['step_index','begin_index','get_timestep_r','set_timesteps','index_for_timestep','_init_step_index','sd3_time_shift','step','first_order_method','scale_model_input'],'SchedulerHarness',env,record)
Scheduler=env['SchedulerHarness']
def scheduler():
    s=Scheduler();s.config=SimpleNamespace(num_train_timesteps=1000,use_flux_shift=False,shift=3.,reverse=True,solver='euler');s._begin_index=None;s.set_timesteps(8,'cpu');return s
s=scheduler();initial=torch.tensor([.3,-.7]);continuous=initial.clone();r_values=[]
for t in s.timesteps:
    r_values.append(float(s.get_timestep_r(t)))
    prediction=.2*continuous+.01*t/1000
    continuous=s.step(prediction,t,continuous,return_dict=False)[0]
split=scheduler();state=initial.clone()
for t in split.timesteps[:3]:state=split.step(.2*state+.01*t/1000,t,state,return_dict=False)[0]
restored=deepcopy(split);state=state.clone()
for t in restored.timesteps[3:]:state=restored.step(.2*state+.01*t/1000,t,state,return_dict=False)[0]
check('Euler_3plus5_matches_8_exactly',torch.equal(state,continuous))
check('MeanFlow_r_is_next_timestep_ending_zero',r_values==s.timesteps_full[1:].tolist() and r_values[-1]==0)
check('scheduler_index_reaches_8',s.step_index==restored.step_index==8)
try:scheduler().step(torch.ones(2),0,initial,return_dict=False)
except ValueError:check('integer_index_not_accepted_as_timestep',True)
else:raise AssertionError('integer timestep')
details['Euler']={'r_values':r_values,'continuous':continuous.tolist(),'split_resume':state.tolist(),'scope':'Deterministic original analytic vector field, actual schedule/Euler methods, synthetic config/state. No neural flow learning or full generation checkpoint recovery.'}
# Trace actual gen_image dispatch: arbitrary kwargs do not replace generation_config.
methods(model,'HunyuanImage3ForCausalMM',['generate'],'GenerateHarness',env,record)
g=env['GenerateHarness']();g._tokenizer=SimpleNamespace(encode=lambda s:[99]);g.config=SimpleNamespace(cfg_distilled=True,use_meanflow=True)
g.generation_config=SimpleNamespace(diff_infer_steps=50,diff_guidance_scale=2.5,flow_shift=3.)
seen=[]
g.pipeline=lambda **kw:(seen.append(kw) or [['fixture-output']])
info=SimpleNamespace(image_height=32,image_width=32,image_token_length=4,add_timestep_token=True,add_guidance_token=True,add_timestep_r_token=True)
kw={'mode':'gen_image','tokenizer_output':SimpleNamespace(tokens=torch.tensor([[1,2,3]])),'batch_gen_image_info':[info],'diff_infer_steps':8}
g.generate(**kw);calls['transparent_generate_driver']+=1
check('gen_image_dispatch_reads_config_not_diff_infer_steps_kwargs',seen[-1]['num_inference_steps']==50)
override=SimpleNamespace(diff_infer_steps=8,diff_guidance_scale=2.5,flow_shift=3.)
g.generate(**kw,generation_config=override);calls['transparent_generate_driver']+=1
check('explicit_generation_config_controls_image_steps',seen[-1]['num_inference_steps']==8)
details['generation_dispatch']={'kwargs_request_steps':8,'self_config_steps':50,'observed_default_steps':seen[0]['num_inference_steps'],'observed_explicit_config_steps':seen[1]['num_inference_steps'],'scope':'Actual gen_image branch with fake tokenizer metadata and capturing pipeline; no model, API or image generation.'}
result={'passed':True,'checks':checks,'check_count':len(checks),'executed_source':record,'details':details,'calls':calls,'CPU_only':True,'weights_downloaded':0,'new_dependencies':0,'full_environment_compatibility_claim':False,'training_or_image_quality_claim':False}
with (D/'image30-runtime-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'checks':len(checks),'calls':calls},ensure_ascii=False))
