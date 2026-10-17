"""Finite CPU probes of already-read pinned diffusion code. No DiT model or weights."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import platform
import sys

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'.references/multimodal-dit/primary-v1/repo'
OUT=ROOT/'research/dit-execution-check-v1.json'
assert not OUT.exists()
report={'started_at':datetime.now(timezone.utc).isoformat(),
        'scope':'CPU fixed tensors and schedules from pinned diffusion helpers, not full model reproduction',
        'commit':'ed81ce2229091fd4ecc9a223645f95cf379d582b','python':platform.python_version(),
        'sources':[],'checks':[],'model_runs':0,'gpu_used':False,'weight_downloads':0}
manifest=json.loads((ROOT/'research/manifests/multimodal-dit-execution-v1.json').read_text(encoding='utf-8'))
for f in manifest['files']:
    if '/diffusion/' not in f['path']: continue
    assert hashlib.sha256((ROOT/f['path']).read_bytes()).hexdigest()==f['sha256']
    report['sources'].append(f)

def record(name,result): report['checks'].append({'name':name,'passed':True,'result':result})
try:
    import numpy as np
    import torch
    torch.set_num_threads(1)
    report['torch']=torch.__version__
    report['numpy']=np.__version__
    sys.path.insert(0,str(CACHE))
    from diffusion import create_diffusion
    from diffusion.respace import space_timesteps
    from diffusion.diffusion_utils import discretized_gaussian_log_likelihood
    full=create_diffusion('')
    short=create_diffusion('250')
    ddim=sorted(space_timesteps(1000,'ddim250'))
    mapped=short.timestep_map
    assert len(mapped)==len(ddim)==250
    assert mapped[0]==0 and mapped[-1]==999 and ddim[-1]==996 and mapped!=ddim
    error=float(np.max(np.abs(short.alphas_cumprod-full.alphas_cumprod[mapped])))
    assert error<1e-14
    record('respacing_preserves_alpha_but_differs_from_ddim_indices',
           {'ordinary_first':mapped[:8],'ordinary_last':mapped[-8:],
            'ddim_first':ddim[:8],'ddim_last':ddim[-8:], 'max_alpha_error':error,
            'map_sha256':hashlib.sha256(json.dumps(mapped).encode()).hexdigest()})

    x=torch.zeros(1,4,2,2)
    t=torch.tensor([5])
    def zero_model(x,t): return torch.zeros(x.shape[0],8,*x.shape[2:])
    out=full.p_mean_variance(zero_model,x,t,clip_denoised=False)
    expected=np.sqrt(full.posterior_variance[5]*full.betas[5])
    assert torch.allclose(out['variance'],torch.full_like(x,expected),rtol=2e-6,atol=0)
    assert float(out['variance'].min())>0
    record('zero_head_parameter_is_positive_geometric_variance',
           {'t':5,'actual':float(out['variance'][0,0,0,0]),'expected':float(expected)})

    leaf=torch.cat([torch.full((1,4,2,2),.1),torch.full((1,4,2,2),.2)],1).requires_grad_()
    noise=torch.linspace(-1,1,16).reshape(1,4,2,2)
    def fixed_output(x,t,**kwargs): return leaf
    terms=full.training_losses(fixed_output,x,t,noise=noise)
    gv=torch.autograd.grad(terms['vb'].sum(),leaf,retain_graph=True)[0]
    gm=torch.autograd.grad(terms['mse'].sum(),leaf,retain_graph=True)[0]
    gl=torch.autograd.grad(terms['loss'].sum(),leaf)[0]
    assert torch.count_nonzero(gv[:,:4])==0 and torch.count_nonzero(gv[:,4:])>0
    assert torch.count_nonzero(gm[:,4:])==0 and torch.count_nonzero(gm[:,:4])>0
    assert torch.allclose(gl,gv+gm,rtol=1e-6,atol=1e-8)
    record('hybrid_loss_detaches_epsilon_for_vb_only',
           {'loss':float(terms['loss'].detach()),'mse':float(terms['mse'].detach()),
            'vb':float(terms['vb'].detach()),'vb_epsilon_grad_nonzero':int(torch.count_nonzero(gv[:,:4])),
            'vb_variance_grad_nonzero':int(torch.count_nonzero(gv[:,4:])),
            'scope':'leaf-output gradients; shared-backbone gradients are not asserted zero'})

    torch.manual_seed(121)
    before=torch.get_rng_state().clone()
    t0=torch.tensor([0])
    sample=full.p_sample(zero_model,x,t0,clip_denoised=False)
    after=torch.get_rng_state().clone()
    expected_mean=full.p_mean_variance(zero_model,x,t0,clip_denoised=False)['mean']
    assert torch.equal(sample['sample'],expected_mean) and not torch.equal(before,after)
    record('last_ddpm_step_masks_noise_but_consumes_rng',{'equal_mean':True,'rng_changed':True})

    value=torch.tensor([2.0])
    ll=discretized_gaussian_log_likelihood(value,means=value,log_scales=torch.zeros(1))
    continuous=torch.distributions.Normal(value,torch.ones(1)).log_prob(value)
    assert not torch.allclose(ll,continuous)
    t0_terms=full.training_losses(fixed_output,torch.full_like(x,2),t0,noise=noise)
    assert torch.isfinite(t0_terms['loss']).all()
    record('discretized_endpoint_is_not_continuous_latent_log_density',
           {'x':2,'mean':2,'sigma':1,'discretized':float(ll[0]),'continuous':float(continuous[0]),
            't0_loss_finite':True,'scope':'semantic counterexample, not an upstream patch'})
    report['passed']=True
except Exception as exc:
    report['passed']=False
    report['error']=repr(exc)
finally:
    report['finished_at']=datetime.now(timezone.utc).isoformat()
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'checks':len(report['checks']),
                  'report':OUT.relative_to(ROOT).as_posix()},ensure_ascii=False))
if not report['passed']: raise SystemExit(1)
