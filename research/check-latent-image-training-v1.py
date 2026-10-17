"""Finite CPU checks for latent training contracts, not a trained LDM run."""
from pathlib import Path
from datetime import datetime, timezone
from types import SimpleNamespace
from inspect import isfunction
import ast
import hashlib
import json
import math
import platform
import numpy as np
import torch
from torch import nn

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-latent-image/implementation-v1/ldm'
OUT=ROOT/'research/latent-image-training-check-v1.json'
assert not OUT.exists()
DT=torch.float64;checks=[];definitions=[]
inventory={r['path']:r for r in json.loads((ROOT/'research/manifests/multimodal-latent-image-implementation-v1.json').read_bytes())['files']}


def ident(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def load(rel,names,extra=None,klass=None):
    p=BASE/rel;identity=ident(p);assert identity['sha256']==inventory[identity['path']]['sha256']
    tree=ast.parse(p.read_text(encoding='utf-8'));body=tree.body
    if klass:body=next(n for n in body if isinstance(n,ast.ClassDef) and n.name==klass).body
    nodes=[n for n in body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
    assert {n.name for n in nodes}==set(names)
    ns=dict(torch=torch,nn=nn,np=np,isfunction=isfunction)
    ns.update(extra or {})
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),ns)
    definitions.append(dict(source=identity,parent_class=klass,loaded_definitions=[dict(name=n.name,start=n.lineno,end=n.end_lineno) for n in nodes],boundary='Only named functions/methods are called as described below; no original complete model constructor'))
    return ns


def record(name,**evidence):checks.append(dict(name=name,passed=True,**evidence))


common=load('ldm/util.py',{'exists','default'})
util=load('ldm/modules/diffusionmodules/util.py',{'make_beta_schedule','make_ddim_timesteps','make_ddim_sampling_parameters','extract_into_tensor','noise_like'})
beta=util['make_beta_schedule']('linear',3,linear_start=.01,linear_end=.09)
straight=util['make_beta_schedule']('sqrt_linear',3,linear_start=.01,linear_end=.09)
assert np.allclose(beta,[.01,.04,.09]) and np.allclose(straight,[.01,.05,.09])
record('Schedule names do not define the interpolation variable',linear=beta.tolist(),sqrt_linear=straight.tolist())

steps=util['make_ddim_timesteps']('uniform',4,10,verbose=False)
assert steps.tolist()==[1,3,5,7,9]
alphacums=np.cumprod(np.full(10,.9));sigmas,alphas,previous=util['make_ddim_sampling_parameters'](alphacums,steps,0.,verbose=False)
assert len(steps)==5 and previous[0]==.9 and previous[0]!=1. and np.all(sigmas==0)
bad=util['make_ddim_timesteps']('uniform',10,10,verbose=False)
try:util['make_ddim_sampling_parameters'](alphacums,bad,0.,verbose=False)
except IndexError as exc:error=str(exc)
else:raise AssertionError('Expected shifted index10 to exceed ten-element schedule')
record('Actual DDIM step count and terminal alpha',requested_steps=4,actual_steps=steps.tolist(),terminal_previous_alpha=float(previous[0]),all_steps_request=bad.tolist(),expected_rejection=error,boundary='CPU helper functions only; sampler register_buffer forces CUDA and was not called.')

v=torch.tensor([2.,6.],dtype=DT);sample_std=v.std();scaled=v/sample_std
assert abs(sample_std.item()-math.sqrt(8))<1e-12
assert abs(scaled.std().item()-1)<1e-12 and abs(scaled.var(correction=0).item()-.5)<1e-12
record('Pooled sample standard deviation is not population standard deviation',sample_std=sample_std.item(),scaled=scaled.tolist(),mean=scaled.mean().item(),population_variance=scaled.var(correction=0).item(),sample_variance=scaled.var().item())

dist=load('ldm/modules/distributions/distributions.py',{'DiagonalGaussianDistribution'})
latent=load('ldm/models/diffusion/ddpm.py',{'get_first_stage_encoding','get_learned_conditioning'},extra={'DiagonalGaussianDistribution':dist['DiagonalGaussianDistribution']},klass='LatentDiffusion')
parameters=torch.tensor([.6,-.2,math.log(.25),0.],dtype=DT).view(1,4,1,1)
posterior=dist['DiagonalGaussianDistribution'](parameters)
holder=SimpleNamespace(scale_factor=2.)
with torch.random.fork_rng(devices=[]):
    torch.manual_seed(314);eps=torch.randn((1,2,1,1));expected=2*(posterior.mean+posterior.std*eps)
    torch.manual_seed(314);z=latent['get_first_stage_encoding'](holder,posterior)
assert torch.equal(z,expected) and not torch.equal(z,2*posterior.mode())
condition_holder=SimpleNamespace(cond_stage_forward=None,cond_stage_model=SimpleNamespace(encode=lambda _:posterior))
condition=latent['get_learned_conditioning'](condition_holder,None)
assert torch.equal(condition,posterior.mean)
record('Target posterior sampling and conditioning posterior mode are separate',seed=314,raw_standard_noise=eps.flatten().tolist(),scaled_target=z.flatten().tolist(),unscaled_condition_mode=condition.flatten().tolist(),boundary='Original Gaussian object and two original methods with synthetic parameters; no image encoder.')

means=np.array([-1.,1.]);within=.25;scale=2.
total=scale**2*(means.var()+within);mode_variance=scale**2*means.var();one_cache=scale*(means+.5*np.array([1.,-1.]))
assert total==5. and mode_variance==4. and one_cache.var()==1.
record('Posterior sampling versus cached means versus one fixed draw',aggregate_variance=total,mode_variance=mode_variance,fixed_cache_values=one_cache.tolist(),fixed_cache_variance=one_cache.var(),boundary='Analytic two-component Gaussian mixture and chosen illustrative noise values, not Monte Carlo or model outputs.')

ddpm=load('ldm/models/diffusion/ddpm.py',{'q_sample','get_loss'},extra={'default':common['default'],'extract_into_tensor':util['extract_into_tensor']},klass='DDPM')
holder=SimpleNamespace(sqrt_alphas_cumprod=torch.tensor([.8],dtype=DT),sqrt_one_minus_alphas_cumprod=torch.tensor([.6],dtype=DT),loss_type='l2')
z0=torch.tensor([1.,-2.],dtype=DT).view(1,2,1,1);noise=torch.tensor([.5,-1.],dtype=DT).view_as(z0);pred=torch.tensor([.2,-.8],dtype=DT).view_as(z0)
zt=ddpm['q_sample'](holder,z0,torch.tensor([0]),noise)
loss=ddpm['get_loss'](holder,pred,noise)
estimated=(zt-.6*pred)/.8;error=(estimated-z0).square().mean()
assert torch.allclose(zt,torch.tensor([1.1,-2.2],dtype=DT).view_as(z0)) and abs(loss.item()-.065)<1e-12
assert torch.allclose(estimated,torch.tensor([1.225,-2.15],dtype=DT).view_as(z0)) and abs(error.item()-.0365625)<1e-12
assert abs(error.item()/loss.item()-.36/.64)<1e-12
record('Direct latent noising and epsilon-to-clean error conversion',noisy=zt.flatten().tolist(),noise_loss=loss.item(),clean_estimate=estimated.flatten().tolist(),clean_error=error.item(),error_ratio=error.item()/loss.item())

class VQSentinel:pass
decoder=load('ldm/models/diffusion/ddpm.py',{'decode_first_stage','differentiable_decode_first_stage'},extra={'VQModelInterface':VQSentinel},klass='LatentDiffusion')
holder=SimpleNamespace(scale_factor=.5,first_stage_model=SimpleNamespace(decode=lambda u:2*u))
inp=torch.tensor([.5],dtype=DT,requires_grad=True)
plain=decoder['decode_first_stage'](holder,inp)
differentiable=decoder['differentiable_decode_first_stage'](holder,inp);differentiable.sum().backward()
assert plain.item()==2 and not plain.requires_grad and differentiable.item()==2 and inp.grad.item()==4
record('Inverse scaling and differentiable decoding are explicit',scaled_latent=.5,scale=.5,decoded=plain.item(),ordinary_requires_grad=plain.requires_grad,differentiable_input_gradient=inp.grad.item(),boundary='Synthetic decoder D(u)=2u; no image decoder or VQ quantization.')

freeze_base=load('ldm/models/diffusion/ddpm.py',{'disabled_train'})
toy=nn.Sequential(nn.Linear(2,2),nn.Dropout(.5))
freeze=load('ldm/models/diffusion/ddpm.py',{'instantiate_first_stage'},extra={'instantiate_from_config':lambda _:toy,'disabled_train':freeze_base['disabled_train']},klass='LatentDiffusion')
owner=nn.Module();freeze['instantiate_first_stage'](owner,None);owner.train()
assert not toy.training and not toy[1].training and all(not p.requires_grad for p in toy.parameters())
record('Original first-stage freezing survives parent train mode',stage_training=toy.training,dropout_training=toy[1].training,all_parameters_frozen=True,boundary='Original freezing method around a toy module; factory and original AE construction not executed.')

values=np.array([-1.,0.,3.]);probs=np.array([.1,.6,.3]);conditional_mean=float(values@probs);median=0.
risks={str(a):dict(l2=float(((values-a)**2)@probs),l1=float(abs(values-a)@probs)) for a in [conditional_mean,median]}
assert abs(conditional_mean-.8)<1e-12 and risks[str(conditional_mean)]['l2']<risks[str(median)]['l2'] and risks[str(conditional_mean)]['l1']>risks[str(median)]['l1']
record('L1 and L2 have different optimal conditional targets',conditional_mean=conditional_mean,conditional_median=median,risks=risks,boundary='Finite conditional target example; not a claim that marginal diffusion noise has this distribution.')

sampler=load('ldm/models/diffusion/ddim.py',{'p_sample_ddim'},extra={'noise_like':util['noise_like']},klass='DDIMSampler')
model=SimpleNamespace(apply_model=lambda x,t,c:pred,parameterization='eps')
holder=SimpleNamespace(model=model,ddim_alphas=np.array([.64]),ddim_alphas_prev=np.array([.9025]),ddim_sqrt_one_minus_alphas=np.array([.6]),ddim_sigmas=np.array([0.]))
with torch.random.fork_rng(devices=[]):
    torch.manual_seed(1);before=torch.get_rng_state().clone();out,clean=sampler['p_sample_ddim'](holder,zt,None,torch.tensor([0]),index=0);after=torch.get_rng_state()
    torch.manual_seed(9);out2,_=sampler['p_sample_ddim'](holder,zt,None,torch.tensor([0]),index=0)
oracle=.95*estimated+math.sqrt(1-.9025)*pred
assert torch.allclose(out,oracle,atol=3e-7,rtol=0) and torch.equal(out,out2) and not torch.equal(before,after)
record('DDIM eta0 step and random-stream consumption',output=out.flatten().tolist(),independent_formula=oracle.flatten().tolist(),clean_estimate=clean.flatten().tolist(),same_output_other_noise_seed=True,random_state_consumed_despite_zero_sigma=True,boundary='One original sampler method with a fixed epsilon oracle; no CUDA schedule setup, denoising network, whole chain or trained model.')

report=dict(created_at=datetime.now(timezone.utc).isoformat(),source=ident(Path(__file__).resolve()),environment=dict(python=platform.python_version(),torch=torch.__version__,numpy=np.__version__,device='cpu'),
    loaded_source_definitions=definitions,checks=checks,check_count=len(checks),passed=True,complete_models_instantiated=False,weights_or_dataset_downloaded=False,optimizer_steps=0,training=False,old_check_scripts_rerun=False)
OUT.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(dict(output=ident(OUT),checks=len(checks),passed=True,full_model=False)))
