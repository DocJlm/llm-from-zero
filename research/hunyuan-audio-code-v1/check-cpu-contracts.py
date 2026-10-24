"""Execute selected original source on CPU. No weights, network, installs or full pipelines.

AST imports are replaced by explicit existing-runtime globals. Encoder/backbone,
ODE and video-reader drivers are labelled stand-ins; small NN components are real.
"""
from pathlib import Path
import ast,types,sys,json,hashlib,math,inspect,logging,collections.abc,re
from dataclasses import dataclass,field,fields
from typing import *
from functools import partial
from itertools import repeat
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from torch.nn.utils.rnn import pad_sequence
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-audio-code-v1'
torch.set_num_threads(2);torch.manual_seed(153)
checks=[];loaded=[];components=[];driver={'encoder_calls':0,'backbone_calls':0,'ode_steps':0,'video_frame_decodes':0};autograd_calls=0
def check(name,ok,detail=None):
    checks.append({'name':name,'passed':bool(ok),'detail':detail});assert ok,name
def close(a,b,atol=1e-6):return torch.allclose(torch.as_tensor(a),torch.as_tensor(b,dtype=torch.as_tensor(a).dtype),atol=atol,rtol=1e-5)
def gradients(y,x):
    global autograd_calls
    autograd_calls+=1;return torch.autograd.grad(y,x,allow_unused=True)
def component(name,obj,*args,**kwargs):
    out=obj(*args,**kwargs);components.append(name);return out
def load(rel,names,extra=None):
    p=C/rel;t=ast.parse(p.read_text(encoding='utf8'));selected=[n for n in t.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
    assert {n.name for n in selected}==set(names),(rel,names)
    m=types.ModuleType('adopted_'+str(len(loaded)));sys.modules[m.__name__]=m;g=m.__dict__
    g.update({'torch':torch,'nn':nn,'F':F,'np':np,'math':math,'dataclass':dataclass,'field':field,'fields':fields,'logging':logging,'logger':logging.getLogger('bounded-contracts'),'partial':partial,'collections':collections,'repeat':repeat,'re':re,'pad_sequence':pad_sequence})
    g.update(extra or {})
    module=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+selected,type_ignores=[])
    exec(compile(ast.fix_missing_locations(module),str(p),'exec'),g)
    loaded.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'definitions':[{'name':n.name,'lines':[n.lineno,n.end_lineno]} for n in selected]})
    return g
fg=load('foley/hunyuanvideo_foley/models/hifi_foley.py',['interleave_two_sequences','decouple_interleaved_two_sequences'])
for a,v in [(4,4),(8,4),(5,3),(2,5)]:
    audio=torch.arange(a,dtype=torch.float32).reshape(1,a,1,1).expand(1,a,1,4).clone()
    visual=(100+torch.arange(v,dtype=torch.float32)).reshape(1,v,1,1).expand(1,v,1,4).clone()
    packed=fg['interleave_two_sequences'](audio,visual)
    restored_a,restored_v=fg['decouple_interleaved_two_sequences'](packed,a,v)
    indices=[math.floor((i+.5)*v/a) for i in range(a)]
    check(f'interleave {a}/{v} keeps audio clock',packed.shape[1]==2*a and close(packed[:,::2],audio))
    check(f'interleave {a}/{v} nearest exact picks',close(packed[:,1::2],visual[:,indices]))
    check(f'decouple {a}/{v} shape and audio',restored_v.shape==visual.shape and close(restored_a,audio))
    if a==2:check('downsample then restore loses visual information',not close(restored_v,visual),restored_v[0,:,0,0].tolist())
rot=load('foley/hunyuanvideo_foley/models/nn/posemb_layers.py',['_to_tuple','get_meshgrid_nd','get_nd_rotary_pos_embed','get_1d_rotary_pos_embed'])
att=load('foley/hunyuanvideo_foley/models/nn/attn_layers.py',['reshape_for_broadcast','rotate_half','apply_rotary_emb','attention'],{'MEMORY_LAYOUT':{'torch':(lambda x:x.transpose(1,2),lambda x:x.transpose(1,2)),'vanilla':(lambda x:x.transpose(1,2),lambda x:x.transpose(1,2))}})
x=torch.randn(2,7,2,4);freq=rot['get_1d_rotary_pos_embed'](4,7,use_real=True)
y,_=att['apply_rotary_emb'](x,x,freq);check('RoPE preserves pair norm',close(x.square().sum(-1),y.square().sum(-1)))
yc,_=att['apply_rotary_emb'](x,x,rot['get_1d_rotary_pos_embed'](4,7,use_real=False));check('real and complex RoPE agree',close(y,yc))
q,k,v=[torch.randn(2,5,2,4) for _ in range(3)];mask=torch.ones(2,1,5,5,dtype=torch.bool);mask[:,:,:,-1]=False
torch_out=att['attention'](q,k,v,mode='torch',attn_mask=mask);manual_out=att['attention'](q,k,v,mode='vanilla',attn_mask=mask)
check('Foley torch attention vs explicit softmax',close(torch_out,manual_out))
mg=load('foley/hunyuanvideo_foley/models/nn/modulate_layers.py',['ModulateDiT','modulate','apply_gate','ckpt_wrapper'])
x=torch.ones(2,3,4);shift2=torch.ones(2,4);scale2=torch.full((2,4),2.)
check('Foley 2D modulation broadcasts',close(mg['modulate'](x,shift2,scale2),torch.full_like(x,4.)))
check('Foley 3D modulation is dropped by source',close(mg['modulate'](x,shift2[:,None].expand_as(x),scale2[:,None].expand_as(x)),x))

# Actual scheduler class, only diffusers configuration/serialization shells adapted.
class SchedulerMixin:pass
class ConfigMixin:pass
class SchedulerOutput:pass
def register_to_config(fn):
    def wrapped(self,*a,**kw):
        b=inspect.signature(fn).bind(self,*a,**kw);b.apply_defaults();self.config=types.SimpleNamespace(**{k:v for k,v in b.arguments.items() if k!='self'});return fn(self,*a,**kw)
    return wrapped
sg=load('foley/hunyuanvideo_foley/utils/schedulers/scheduling_flow_match_discrete.py',['FlowMatchDiscreteScheduler'],{'SchedulerMixin':SchedulerMixin,'ConfigMixin':ConfigMixin,'register_to_config':register_to_config,'FlowMatchDiscreteSchedulerOutput':SchedulerOutput})
for reverse,pred in [(True,-5.),(False,5.)]:
    scheduler=sg['FlowMatchDiscreteScheduler'](reverse=reverse);scheduler.set_timesteps(4,device='cpu');x=torch.tensor([-2.])
    check(f'scheduler endpoints reverse={reverse}',len(scheduler.sigmas)==5 and len(scheduler.timesteps)==4 and float(scheduler.sigmas[0])==float(reverse))
    for t in scheduler.timesteps:x=scheduler.step(torch.tensor([pred]),t,x,return_dict=False)[0]
    check(f'scheduler signed velocity endpoint reverse={reverse}',close(x,torch.tensor([3.])))
s=sg['FlowMatchDiscreteScheduler']();s.set_timesteps(2)
try:s.step(torch.ones(1),0,torch.zeros(1),return_dict=False)
except ValueError:check('scheduler refuses integer loop index',True)
else:check('scheduler refuses integer loop index',False)

# Original frame selection function, synthetic reader only, no media decoding claim.
class Frame:
    def __init__(self,t):self.time=t
    def to_ndarray(self,format):driver['video_frame_decodes']+=1;return np.full((1,1,3),self.time)
class Container:
    def __init__(self,times):self.times=times;self.streams=types.SimpleNamespace(video=[types.SimpleNamespace(guessed_rate=2)])
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def demux(self,stream):return [types.SimpleNamespace(decode=lambda:[Frame(t) for t in self.times])]
reader=types.SimpleNamespace(times=[0.,.5,1.]);av=types.SimpleNamespace(open=lambda path:Container(reader.times))
fv=load('foley/hunyuanvideo_foley/utils/feature_utils.py',['get_frames_av'],{'av':av})
frames,duration=fv['get_frames_av']('synthetic-reader',4)
check('Foley future decoded frame fills crossed sample slots',frames[:,0,0,0].tolist()==[0.,.5,.5,1.,1.])
check('Foley selected count defines returned duration',duration==1.25)
reader.times=[0.,15.,15.1];frames,duration=fv['get_frames_av']('synthetic-reader',25)
check('default 15s boundary can include 376th frame',len(frames)==376 and duration==15.04)

# Actual CFM wrapper; fake encoder/backbone expose data flow, not model quality.
ug=load('auk/src/auk/model/utils.py',['exists','lens_to_mask','is_package_available'])
class EncoderDriver(nn.Module):
    def __init__(self):super().__init__();self.p=nn.Parameter(torch.zeros(1));self.config=types.SimpleNamespace(text_config=types.SimpleNamespace(num_hidden_layers=2))
    def forward(self,**kw):
        driver['encoder_calls']+=1;b,n=kw['attention_mask'].shape
        a=torch.tensor([1.,2.,3.,4.]).expand(b,n,4)+self.p
        z=torch.tensor([4.,1.,3.,2.]).expand(b,n,4)+self.p
        return types.SimpleNamespace(hidden_states=(torch.full_like(a,999.),a,z))
class BackboneDriver(nn.Module):
    def __init__(self):super().__init__();self.dim=4;self.p=nn.Parameter(torch.zeros(1));self.calls=[]
    def forward(self,**kw):
        driver['backbone_calls']+=1;self.calls.append(kw)
        if kw.get('cfg_infer'):return torch.cat([torch.full_like(kw['x'],2.),torch.ones_like(kw['x'])])
        return torch.zeros_like(kw['x'])+self.p
    def clear_cache(self):pass
def ode_driver(fn,y,grid,**kw):
    states=[y]
    for t,t1 in zip(grid[:-1],grid[1:]):
        driver['ode_steps']+=1;y=y+(t1-t)*fn(t,y);states.append(y)
    return torch.stack(states)
cg=load('auk/src/auk/model/cfm_edit.py',['CFMEdit'],{**ug,'random':lambda:.99,'odeint':ode_driver})
encoder=EncoderDriver();backbone=BackboneDriver();cfm=cg['CFMEdit'](backbone,encoder,None,2)
text={'attention_mask':torch.tensor([[1,1,0],[1,1,1]]),'input_features':torch.ones(2,3)}
fused,cmask=cfm.encode_text(text,'cpu');expected=.5*(F.layer_norm(torch.tensor([1.,2.,3.,4.]),[4])+F.layer_norm(torch.tensor([4.,1.,3.,2.]),[4]))
check('AuK excludes embedding layer and starts softmax uniform',close(fused[0,0],expected))
grads=gradients(fused[...,0].sum(),[cfm.layer_weights,cfm.layer_scale]);check('fusion parameters receive gradients',all(g is not None and torch.isfinite(g).all() for g in grads))
check('original wrapper freezes encoder',not encoder.p.requires_grad)
with torch.no_grad():cfm.layer_weights.add_(10)
fused_shift,_=cfm.encode_text(text,'cpu');check('softmax invariant to common logit shift',close(fused_shift,fused))
inp=torch.tensor([[[1.,1.],[99.,99.],[99.,99.]],[[3.,3.],[3.,3.],[3.,3.]]]);lens=torch.tensor([1,3]);ref=torch.ones(2,1,2)
loss,_,_=cfm(inp,text,ref_latent=ref,lens=lens,time=torch.full((2,),.5),x0=torch.zeros_like(inp),apply_cond_drop=False)
check('CFM loss averages all valid scalars',close(loss,torch.tensor(7.)))
draws=iter([.1,.99]);cg['random']=lambda:next(draws)
cfm(inp,text,ref_latent=ref,lens=lens,time=torch.full((2,),.5),x0=torch.zeros_like(inp))
last=backbone.calls[-1];check('acoustic drop keeps semantic embeddings',last['drop_audio_cond'] and not last['drop_text'] and close(last['text'],fused_shift))
draws=iter([.99,.1]);cg['random']=lambda:next(draws)
cfm(inp,text,ref_latent=ref,lens=lens,time=torch.full((2,),.5),x0=torch.zeros_like(inp))
check('unconditional override drops both batch-wide flags',backbone.calls[-1]['drop_audio_cond'] and backbone.calls[-1]['drop_text'])
out,trajectory=cfm.sample(ref,text,torch.tensor([3,4]),steps=4,cfg_strength=2.,seed=153)
check('AuK CFG strength2 integrates c+2(c-u)',close(trajectory[-1]-trajectory[0],torch.full_like(trajectory[0],4.)))
check('same per-example seed reuses noise prefix',close(trajectory[0,0,:2],trajectory[0,1,:2]))
check('reference assembled outside target ODE state',out.shape==(2,4,2) and close(out[:,0],ref[:,0]))

# DMD routing and denominators are real source functions; no student/teacher model run.
dg=load('auk/src/auk/train/distill/dmd/system.py',['weighted_mse','sample_decoupled_time','DMDConfig','DMDSystem'],{'APG_EPS':1e-12})
pred=inp.clone().requires_grad_();valid=ug['lens_to_mask'](lens,3);weights=torch.ones(2)
pooled=dg['weighted_mse'](pred,torch.zeros_like(pred),valid,weights,1e-5)
equal=dg['weighted_mse'](pred,torch.zeros_like(pred),valid,weights,1e-5,mean_per_sample=True)
check('DMD pooled scalar mean',close(pooled,torch.tensor(7.)))
check('regression equal-example mean',close(equal,torch.tensor(5.)))
route=types.SimpleNamespace(regression_only_tasks=('ss','music','fisher'));batch={'clean':inp,'tasks':['ss','tts']}
dw,rw=dg['DMDSystem'].routing_weights(route,batch);check('task routing complementary weights',dw.tolist()==[0.,1.] and rw.tolist()==[1.,0.])
routed=dg['weighted_mse'](pred,torch.zeros_like(pred),valid,dw,1e-5);gp=gradients(routed,[pred])[0]
check('routed-out sample and padding have zero loss gradient',not gp[0].any() and bool(gp[1].abs().sum()>0))
allzero=dg['weighted_mse'](pred,torch.zeros_like(pred),valid,torch.zeros(2),1e-5);gz=gradients(allzero,[pred])[0]
check('all-routed-out loss finite zero, not optimizer-state claim',float(allzero.detach())==0 and not gz.any())
try:dg['DMDSystem'].routing_weights(route,{'clean':inp,'tasks':[None,'tts']})
except ValueError:check('routed missing task rejected',True)
else:check('routed missing task rejected',False)

# Real small neural components. RoPE disabled explicitly, not replaced with fake attention.
mods=load('auk/src/auk/model/modules.py',['SinusPositionEmbedding','ConvPositionEmbedding','AdaLayerNorm','AdaLayerNorm_Final','SwiGLU','SwiGLUFeedForward','Attention','AttnProcessor','JointAttnProcessor','DiTBlock','MMDiTBlock','TimestepEmbedding'],{'is_package_available':ug['is_package_available']})
block=mods['MMDiTBlock'](dim=16,heads=2,dim_head=8,ff_mult=2,dropout=0,attn_mask_enabled=True).eval()
x=torch.randn(2,4,16,requires_grad=True);ctx=torch.randn(2,3,16,requires_grad=True);t=torch.randn(2,16);am=torch.tensor([[1,1,0,0],[1,1,1,1]],dtype=torch.bool);tm=torch.tensor([[1,0,0],[1,1,1]],dtype=torch.bool)
c0,x0=component('AuK MMDiT small torch no-RoPE',block,x,ctx,t,mask=am,c_mask=tm)
xp=x.detach().clone();cp=ctx.detach().clone();xp[~am]=1000;cp[~tm]=-1000
c1,x1=component('AuK MMDiT padding perturbation',block,xp,cp,t,mask=am,c_mask=tm)
check('MMDiT valid audio unaffected by masked padding',close(x0[am],x1[am]))
check('MMDiT valid text unaffected by masked padding',close(c0[tm],c1[tm]))
gx,gc=gradients(x0[am].square().mean()+c0[tm].square().mean(),[x,ctx]);check('MMDiT masked input gradients zero',not gx[~am].any() and not gc[~tm].any())
check('MMDiT valid input gradients finite nonzero',torch.isfinite(gx).all() and torch.isfinite(gc).all() and gx[am].abs().sum()>0 and gc[tm].abs().sum()>0)
ag=load('auk/src/auk/model/flux2_edit.py',['AudioPromptEmbedding'],{'ConvPositionEmbedding':mods['ConvPositionEmbedding']})
emb=ag['AudioPromptEmbedding'](2,16).eval();tar=torch.randn(1,3,2);ref2=torch.randn(1,2,2)
xa,ra=component('AuK AudioPromptEmbedding full',emb,tar,ref2)
xb,rb=component('AuK AudioPromptEmbedding acoustic-drop',emb,tar,ref2,drop_audio_cond=True)
check('reference drop leaves target embedding unchanged',close(xa,xb))
check('zero reference retains biased reference slots',ra.shape==rb.shape and bool(rb.abs().sum()>0) and not close(ra,rb))

# Exact imported Conv1d + verified padding helper: kernel7 looks ahead three frames.
ops=load('auk/src/auk/model/vae/modules/commons/ops.py',['get_padding','init_weights'])
conv=load('auk/src/auk/model/vae/modules/commons/layers.py',['Conv1d','ConvTranspose1d'],{'get_padding':ops['get_padding']})
look=conv['Conv1d'](1,1,7,causal=False,bias=False);causal=conv['Conv1d'](1,1,7,causal=True,bias=False)
with torch.no_grad():look.weight.fill_(1);causal.weight.fill_(1)
impulse=torch.zeros(1,1,12);impulse[0,0,8]=1
yl=component('AuK VAE noncausal pre-conv',look,impulse);yc=component('AuK VAE causal conv',causal,impulse)
check('kernel7 symmetric pre-conv first response at t-3',int(yl[0,0].nonzero()[0])==5)
check('causal conv no response before event',int(yc[0,0].nonzero()[0])==8)

# PE pure duration functions; no external LLM, ASR, audio loading or API clients.
pg=load('auk/src/auk/infer/pe.py',['_utf8_byte_count','_normalize_language','_resolve_text_language','_tts_utf8_weight','_f5_local_speed','_estimate_f5_instruct_duration','_estimate_f5_zero_shot_duration','_spoken_duration','_content_scaled_duration','_quantize_model_duration'],{'_CJK_RE':re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff]'),'_EN_WORD_RE':re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*"),'TTS_SEC_PER_UTF8_BYTE':{'en':.0656,'zh':.0803},'F5_SHORT_TEXT_BYTE_THRESHOLD':10,'F5_SHORT_TEXT_SPEED':.3,'F5_SAMPLE_RATE':24000,'F5_HOP_LENGTH':256,'MODEL_LATENT_FRAMES_PER_SECOND':50,'PromptEnhancerError':ValueError})
check('PE mixed script uses language-weighted bytes',abs(pg['_tts_utf8_weight']('A船','zh')-(.0656+3*.0803))<1e-12)
check('PE short text speed correction boundary',pg['_f5_local_speed']('船停了')==.3 and pg['_f5_local_speed']('船又停了')==1)
check('PE content duration uses word estimate, not UTF8 ratio',math.isclose(pg['_content_scaled_duration']('content_edit','replace',{'orig':'a','new':'elephant'},6.,'a boat','en'),6.,rel_tol=0,abs_tol=1e-12))
quant=[]
for value in [.01,.03,1.006,1.016,3.14,17.78]:
    frames,seconds=pg['_quantize_model_duration'](value);quant.append((value,frames,seconds));check(f'PE duration round-trip through ceil {value}',math.ceil(seconds*50)==frames)
for value in [0.,-1.,float('nan'),float('inf')]:
    try:pg['_quantize_model_duration'](value)
    except ValueError:check('PE rejects invalid target duration '+str(value),True)
    else:check('PE rejects invalid target duration '+str(value),False)

out={'passed':True,'checks':checks,'check_count':len(checks),'loaded_source_definitions':loaded,'runtime':{'python':sys.version.split()[0],'torch':torch.__version__,'numpy':np.__version__,'device':'cpu'},'actual_small_component_forward_calls':len(components),'component_calls':components,'autograd_calls':autograd_calls,'optimizer_updates':0,'complete_model_forward':0,'stand_in_driver_calls':driver,'adaptations':['AST imports supplied by existing CPU Torch/NumPy','scheduler config registration shell; original numerical methods unchanged','CFM encoder/backbone and Euler integrator are explicit stand-ins','video reader is synthetic timestamps, no media decoded','MMDiT uses real torch attention with rope=None; no x_transformers/Flash implementation test'],'pe_quantization':quant,'weights_downloaded':False,'dependencies_installed':False,'media_listened':False,'full_training':False,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
with (D/'cpu-contracts-v2.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:out[k] for k in ['passed','check_count','actual_small_component_forward_calls','autograd_calls','optimizer_updates','complete_model_forward','stand_in_driver_calls']}))
