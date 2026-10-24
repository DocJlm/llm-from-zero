"""Execute only read, SHA-locked AST definitions with small original CPU inputs.

No weights are loaded. Attention/CrossAttention are genuine upstream classes.
The tokenizer/encoder used to exercise encode_prompt are transparent non-neural
fixtures. This is not an End2End/DiT/checkpoint inference run.
"""
from pathlib import Path
from types import SimpleNamespace
from typing import Tuple,Union,Optional,List
import ast,json,hashlib,math
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-code-v1/dit'
torch.set_num_threads(1);torch.manual_seed(931)
source_rows=json.loads((D/'acquisition-v1.json').read_bytes())['sources']
sha_map={r['path']:r['sha256'] for r in source_rows}
extracted=[]
def load_defs(name,names,env,owner=None):
    p=C/name;data=p.read_bytes();assert hashlib.sha256(data).hexdigest()==sha_map[p.relative_to(R).as_posix()]
    tree=ast.parse(data.decode('utf8'))
    body=tree.body if owner is None else next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==owner).body
    nodes=[x for x in body if isinstance(x,(ast.ClassDef,ast.FunctionDef)) and x.name in names]
    assert {x.name for x in nodes}==set(names)
    for node in nodes:
        assert not getattr(node,'decorator_list',[]),'No silent decorator removal allowed'
        extracted.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(data).hexdigest(),'definition':(owner+'.' if owner else '')+node.name,'lines':[node.lineno,node.end_lineno]})
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),env)
base={'torch':torch,'nn':nn,'F':F,'np':np,'Tuple':Tuple,'Union':Union,'Optional':Optional,'List':List}
attn=dict(base)
load_defs('hydit/modules/attn_layers.py',['reshape_for_broadcast','rotate_half','apply_rotary_emb','Attention','CrossAttention'],attn)
pos=dict(base)
load_defs('hydit/modules/posemb_layers.py',['_to_tuple','get_fill_resize_and_crop','get_meshgrid','get_2d_rotary_pos_embed','get_2d_rotary_pos_embed_from_grid','get_1d_rotary_pos_embed'],pos)
checks=[];details={};calls={'upstream_attention_forward':0,'upstream_cross_attention_forward':0,'transparent_encode_prompt_driver':0,'autograd_calls':0,'optimizer_steps':0,'full_DiT_or_End2End_forward':0,'pretrained_text_encoder_calls':0,'Flash_GPU_calls':0}
def check(name,cond):
    assert cond,name
    checks.append(name)
def close(name,a,b,atol=2e-6,rtol=2e-6):
    err=float((a-b).abs().max());check(name,torch.allclose(a,b,atol=atol,rtol=rtol));return err
# Independent projected q/k normalization + softmax oracle.
def oracle_norm(x,norm):
    if isinstance(norm,nn.Identity):return x
    return (x-x.mean(-1,keepdim=True))*torch.rsqrt(x.var(-1,unbiased=False,keepdim=True)+norm.eps)*norm.weight+norm.bias
def manual_attention(q,k,v):
    logits=torch.einsum('bhid,bhjd->bhij',q,k)/math.sqrt(q.shape[-1])
    weights=torch.softmax(logits,dim=-1)
    return torch.einsum('bhij,bhjd->bhid',weights,v)
attention_rows=[]
for norm in [False,True]:
    m=attn['Attention'](16,2,qk_norm=norm).eval()
    x=torch.randn(2,3,16,requires_grad=True)
    y=m(x)[0];calls['upstream_attention_forward']+=1
    z=F.linear(x,m.Wqkv.weight,m.Wqkv.bias).reshape(2,3,3,2,8)
    q,k,v=[z[:,:,i].permute(0,2,1,3) for i in range(3)]
    q=oracle_norm(q,m.q_norm);k=oracle_norm(k,m.k_norm)
    ref=F.linear(manual_attention(q,k,v).permute(0,2,1,3).reshape(2,3,16),m.out_proj.weight,m.out_proj.bias)
    error=close(f'self_qknorm_{norm}_manual_oracle',y,ref)
    gy=torch.autograd.grad(y.square().sum(),x,retain_graph=True)[0];calls['autograd_calls']+=1
    gr=torch.autograd.grad(ref.square().sum(),x)[0];calls['autograd_calls']+=1
    graderr=close(f'self_qknorm_{norm}_gradient',gy,gr,atol=2e-5,rtol=2e-5)
    check(f'self_qknorm_{norm}_nonzero_gradient',float(gy.abs().sum())>0)
    attention_rows.append({'kind':'self','qk_norm':norm,'output_max_abs':error,'gradient_max_abs':graderr})
    m=attn['CrossAttention'](16,12,2,qk_norm=norm).eval()
    x=torch.randn(2,3,16,requires_grad=True);text=torch.randn(2,5,12,requires_grad=True)
    y=m(x,text,None,1,1)[0];calls['upstream_cross_attention_forward']+=1
    q=oracle_norm(F.linear(x,m.q_proj.weight,m.q_proj.bias).reshape(2,3,2,8),m.q_norm).permute(0,2,1,3)
    kv=F.linear(text,m.kv_proj.weight,m.kv_proj.bias).reshape(2,5,2,2,8)
    k=oracle_norm(kv[:,:,0],m.k_norm).permute(0,2,1,3);v=kv[:,:,1].permute(0,2,1,3)
    ref=F.linear(manual_attention(q,k,v).permute(0,2,1,3).reshape(2,3,16),m.out_proj.weight,m.out_proj.bias)
    error=close(f'cross_qknorm_{norm}_manual_oracle',y,ref)
    gy=torch.autograd.grad(y.square().sum(),(x,text),retain_graph=True);calls['autograd_calls']+=1
    gr=torch.autograd.grad(ref.square().sum(),(x,text));calls['autograd_calls']+=1
    graderr=max(close(f'cross_qknorm_{norm}_gradient_{i}',a,b,atol=2e-5,rtol=2e-5) for i,(a,b) in enumerate(zip(gy,gr)))
    check(f'cross_qknorm_{norm}_text_gets_gradient',float(gy[1].abs().sum())>0)
    attention_rows.append({'kind':'cross','qk_norm':norm,'output_max_abs':error,'gradient_max_abs':graderr})
details['attention']=attention_rows
# Same shape with pre-projection norm is not the adopted operation.
x=torch.randn(2,3,16)*torch.arange(1,17)
w=torch.randn(16,16)
after=F.layer_norm(F.linear(x,w).reshape(2,3,2,8),(8,))
before=F.linear(F.layer_norm(x,(16,)),w).reshape(2,3,2,8)
check('project_then_per_head_LN_not_pre_projection_LN',not torch.allclose(after,before))
# Paper formula versus actual integer box + endpoint=False meshgrid.
geometry=[]
for h,w,S in [(4,2,8),(5,3,8),(3,5,8),(5,5,8),(7,2,9)]:
    start,stop=pos['get_fill_resize_and_crop']((h,w),S)
    grid=pos['get_meshgrid'](start,stop,(h,w))
    check(f'grid_{h}_{w}_{S}_shape',grid.shape==(2,h,w))
    check(f'grid_{h}_{w}_{S}_row_major_x_first',np.all(grid[0]==grid[0,0:1,:]) and np.all(grid[1]==grid[1,:,0:1]))
    geometry.append({'hw':[h,w],'S':S,'start':list(start),'stop':list(stop),'x':grid[0,0].tolist(),'y':grid[1,:,0].tolist()})
check('integer_ratio_actual_x2_4_y0_2_4_6',geometry[0]['x']==[2.,4.] and geometry[0]['y']==[0.,2.,4.,6.])
paper_zero_x=np.array([8/2+8/5*(j-3/2) for j in range(3)])
actual=np.array(geometry[1]['x']);delta=actual-paper_zero_x
check('rounded_resize_not_constant_translation',not np.allclose(delta,delta[0]))
details['geometry']={'rows':geometry,'noninteger_paper_zero_x':paper_zero_x.tolist(),'noninteger_code_minus_paper':delta.tolist(),'scope':'Paper continuous equation vs current integer crop helper, not a quality comparison.'}
# Real/complex rotary and constant translation. Cross q-only offsets do matter.
q=torch.randn(1,6,2,8);k=torch.randn_like(q)
real=pos['get_2d_rotary_pos_embed'](8,(2,3),use_real=True)
complex_freq=pos['get_2d_rotary_pos_embed'](8,(2,3),use_real=False)
qr,kr=attn['apply_rotary_emb'](q,k,real)
qc,kc=attn['apply_rotary_emb'](q,k,complex_freq)
close('real_vs_complex_rope_q',qr,qc);close('real_vs_complex_rope_k',kr,kc)
qh,kh=attn['apply_rotary_emb'](q.permute(0,2,1,3),k.permute(0,2,1,3),real,head_first=True)
close('head_first_rope_q',qr,qh.permute(0,2,1,3));close('head_first_rope_k',kr,kh.permute(0,2,1,3))
r0=pos['get_2d_rotary_pos_embed'](8,(0,0),(2,3),(2,3))
r2=pos['get_2d_rotary_pos_embed'](8,(2,2),(4,5),(2,3))
q0,k0=attn['apply_rotary_emb'](q,k,r0);q2,k2=attn['apply_rotary_emb'](q,k,r2)
self0=torch.einsum('bihd,bjhd->bhij',q0,k0);self2=torch.einsum('bihd,bjhd->bhij',q2,k2)
close('self_scores_constant_xy_translation',self0,self2,atol=3e-6)
cross0=torch.einsum('bihd,bjhd->bhij',q0,k);cross2=torch.einsum('bihd,bjhd->bhij',q2,k)
check('q_only_cross_scores_not_translation_invariant',not torch.allclose(cross0,cross2))
details['rope']={'real_complex_equivalent':True,'head_first_equivalent':True,'self_translation_max_abs':float((self0-self2).abs().max()),'q_only_cross_translation_max_abs':float((cross0-cross2).abs().max()),'scope':'Small FP32 source functions, no Flash/CUDA/FP16/full trained model.'}
# Execute the actual encode_prompt method with disclosed deterministic fixtures.
class NotTextualInversion:pass
class NotLoraLoader:pass
class ToyTokenizer:
    model_max_length=3
    def __call__(self,prompts,**kwargs):
        items=[prompts] if isinstance(prompts,str) else prompts
        ids=torch.tensor([[11,0,0] if x in ['A','negA'] else [21,22,0] for x in items])
        return SimpleNamespace(input_ids=ids,attention_mask=(ids!=0).long())
    def batch_decode(self,ids):return ['unused']*len(ids)
class ToyEncoder:
    dtype=torch.float32
    def __call__(self,ids,attention_mask):return (ids.float().unsqueeze(-1),)
encenv={**base,'TextualInversionLoaderMixin':NotTextualInversion,'LoraLoaderMixin':NotLoraLoader,'logger':SimpleNamespace(warning=lambda *args:None)}
load_defs('hydit/diffusion/pipeline.py',['encode_prompt'],encenv,owner='StableDiffusionPipeline')
fixture=SimpleNamespace(text_encoder=ToyEncoder(),tokenizer=ToyTokenizer())
batch_rows=[]
for prompts,n in [(['A','B'],1),(['A'],2),(['A','B'],2)]:
    embeddings,negative,masks,nmasks=encenv['encode_prompt'](fixture,prompts,torch.device('cpu'),n,True,['neg'+x for x in prompts])
    calls['transparent_encode_prompt_driver']+=1
    expected_masks=(embeddings[:,:,0]!=0).long()
    aligned=torch.equal(masks,expected_masks)
    expected=(len(prompts)==1 or n==1)
    check(f'encode_prompt_{len(prompts)}prompts_{n}images_alignment',aligned==expected)
    check(f'encode_prompt_negative_{len(prompts)}_{n}_same_alignment',torch.equal(nmasks,(negative[:,:,0]!=0).long())==expected)
    batch_rows.append({'prompts':prompts,'images_per_prompt':n,'embedding_row_tags':embeddings[:,0,0].tolist(),'masks':masks.tolist(),'expected_masks':expected_masks.tolist(),'aligned':aligned})
details['batch_prompt_mask']={'rows':batch_rows,'finding':'Two differing prompts with two images each produce embedding order A,A,B,B but mask order A,B,A,B. The standard single-prompt CLI is not this failing case.','fixture_scope':'Actual upstream encode_prompt control flow; fake non-neural tokenizer/encoder; no tokenizer correctness or pretrained-model quality claim.'}
# Gaussian v is a rotation parameterization, not a straight-line flow target.
genv={'th':torch,'np':np,'assert_shape':lambda *xs:None}
load_defs('hydit/diffusion/gaussian_diffusion.py',['_extract_into_tensor'],genv)
load_defs('hydit/diffusion/gaussian_diffusion.py',['q_sample','_velocity_from_xstart_and_noise','_predict_xstart_from_v'],genv,owner='GaussianDiffusion')
alpha=np.array([.2,.6,.9],dtype=np.float64);sigma=np.sqrt(1-alpha**2)
fixture=SimpleNamespace(sqrt_alphas_cumprod=alpha,sqrt_one_minus_alphas_cumprod=sigma)
data=torch.tensor([[[[.2,-.7]]],[[[.8,.1]]],[[[-.3,.6]]]])
noise=torch.tensor([[[[-1.,.2]]],[[[.5,-.4]]],[[[.7,.9]]]])
t=torch.tensor([0,1,2])
xt=genv['q_sample'](fixture,data,t,noise)
v=genv['_velocity_from_xstart_and_noise'](fixture,data,t,noise)
restored=genv['_predict_xstart_from_v'](fixture,xt,t,v)
close('v_x0_round_trip',restored,data,atol=1e-6)
a=torch.tensor(alpha,dtype=torch.float32)[:,None,None,None];s=torch.tensor(sigma,dtype=torch.float32)[:,None,None,None]
close('v_oracle',v,a*noise-s*data);close('q_sample_oracle',xt,a*data+s*noise)
check('v_not_linear_noise_minus_data',not torch.allclose(v,noise-data))
details['v_prediction']={'roundtrip_max_abs':float((restored-data).abs().max()),'alpha':alpha.tolist(),'sigma':sigma.tolist(),'v':v.tolist(),'linear_flow_noise_minus_data':(noise-data).tolist(),'scope':'Three actual algebra methods; assert_shape is a disclosed no-op fixture and input shapes independently checked. No Gaussian sampler/training loss executed.'}
check('v_fixture_shapes_independently_checked',data.shape==noise.shape==xt.shape==v.shape==restored.shape==(3,1,1,2))
result={'passed':True,'torch':torch.__version__,'CPU_only':True,'checks':checks,'check_count':len(checks),'executed_source_definitions':extracted,'details':details,'calls':calls,'new_weights':0,'new_dependencies':0,'GPU':0,'training_completed':False,'full_environment_compatibility_claim':False}
with (D/'dit-contracts-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'checks':len(checks),'calls':calls},ensure_ascii=False))
