"""Finite guidance checks. No model checkpoint, dataset or full model execution."""
from pathlib import Path
from datetime import datetime, timezone
from types import SimpleNamespace
import ast
import enum
import hashlib
import json
import math
import platform
import traceback
import numpy as np
import torch as th
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references/multimodal-latent-image/guidance-v1'
OUT = ROOT / 'research/latent-image-guidance-check-v1.json'
assert not OUT.exists()
inventory = {r['path']: r for r in json.loads((ROOT/'research/manifests/multimodal-latent-image-guidance-v1.json').read_bytes())['files']}
checks, loaded = [], []
DT = th.float64


def ident(p):
    b = p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def load(rel, names, extra=None, parent=None):
    p = BASE / rel
    identity = ident(p)
    assert identity['sha256'] == inventory[identity['path']]['sha256']
    tree = ast.parse(p.read_text(encoding='utf-8'))
    body = tree.body
    if parent:
        body = next(n for n in body if isinstance(n, ast.FunctionDef) and n.name == parent).body
    nodes = [n for n in body if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name in names]
    assert {n.name for n in nodes} == set(names)
    ns = dict(th=th, np=np, math=math, enum=enum, F=F)
    ns.update(extra or {})
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(p), 'exec'), ns)
    loaded.append(dict(source=identity, parent=parent, definitions=[dict(name=n.name, start=n.lineno, end=n.end_lineno) for n in nodes]))
    return ns


def close(a, b, tol=1e-6):
    assert abs(float(a)-float(b)) <= tol, (float(a), float(b), tol)


def record(name, **evidence):
    checks.append(dict(name=name, passed=True, **evidence))


report = dict(created_at=datetime.now(timezone.utc).isoformat(), source=ident(Path(__file__)),
              environment=dict(python=platform.python_version(), torch=th.__version__, numpy=np.__version__, device='cpu',
                               dtype='float64 inputs; original helpers explicitly cast schedule/mean/gradient to float32'),
              weights_downloaded=False, datasets_downloaded=False, full_models_run=False, optimizer_steps=0,
              loaded_definitions=loaded, checks=checks,
              boundary='AST definitions are original author code. Only named finite paths below executed; loading a class is not executing every branch.')
try:
    x = th.tensor(math.log(3), dtype=DT, requires_grad=True)
    p = th.sigmoid(x)
    raw = 2*th.log(p)
    normalized = raw-th.log(p**2+(1-p)**2)
    gr = th.autograd.grad(raw, x, retain_graph=True)[0]
    gn = th.autograd.grad(normalized, x)[0]
    close(gr, .5, 1e-12); close(gn, .2, 1e-12)
    record('Powering a fixed label likelihood differs from renormalizing across labels',
           x=x.item(), label_probability=p.item(), power=2, raw_log_gradient=gr.item(),
           label_normalized_probability=normalized.exp().item(), normalized_log_gradient=gn.item(),
           missing_normalizer_derivative=(gr-gn).item())

    weight = th.tensor(1., dtype=DT, requires_grad=True)
    def classifier(value, t):
        z = value.reshape(len(value), -1)[:, 0]*weight
        return th.stack([z, th.zeros_like(z)], dim=1)
    cond = load('guided/scripts/classifier_sample.py', {'cond_fn'},
                {'classifier': classifier, 'args': SimpleNamespace(classifier_scale=2.)}, parent='main')['cond_fn']
    batch = th.full((2,1,1,1), math.log(3), dtype=DT, requires_grad=True)
    with th.no_grad():
        g = cond(batch, th.ones(2, dtype=th.long), y=th.zeros(2, dtype=th.long))
    assert th.allclose(g, th.full_like(g,.5), atol=1e-12, rtol=0)
    assert batch.grad is None and weight.grad is None
    record('Original cond_fn locally enables input gradients and sums independent examples',
           batch_size=2, gradients=g.flatten().tolist(), classifier_parameter_grad=weight.grad,
           caller_input_grad=batch.grad, boundary='Manual binary linear logits; no noisy-image classifier constructed. Sum avoids a batch-size divisor.')

    gd = load('guided/guided_diffusion/gaussian_diffusion.py',
              {'ModelMeanType','ModelVarType','LossType','GaussianDiffusion','_extract_into_tensor'})
    kwargs = dict(betas=np.array([.1,.2,.3]), model_mean_type=gd['ModelMeanType'].EPSILON,
                  model_var_type=gd['ModelVarType'].FIXED_SMALL, loss_type=gd['LossType'].MSE)
    diffusion = gd['GaussianDiffusion'](**kwargs)
    xt = th.full((1,1,1,1), math.log(3), dtype=DT)
    t = th.tensor([1]); kw = {'y': th.tensor([0])}
    eps_model = lambda x,t,**kw: th.full_like(x,.25)
    base = diffusion.p_mean_variance(eps_model,xt,t,clip_denoised=False,model_kwargs=kw)
    mean = diffusion.condition_mean(cond,base,xt,t,model_kwargs=kw)
    guided = diffusion.condition_score(cond,base,xt,t,model_kwargs=kw)
    eps0 = diffusion._predict_eps_from_xstart(xt,t,base['pred_xstart'])
    eps1 = diffusion._predict_eps_from_xstart(xt,t,guided['pred_xstart'])
    close(mean.item()-base['mean'].item(), 1/28)
    close(eps1.item()-eps0.item(), -math.sqrt(.28)*.5)
    close(guided['pred_xstart'].item()-base['pred_xstart'].item(), .28*.5/math.sqrt(.72))
    close(guided['mean'].item()-base['mean'].item(), .2*.5/math.sqrt(.8))
    record('Original mean guidance and score guidance use different finite-step coefficients',
           betas=kwargs['betas'].tolist(), index=1, alpha_bar=.72, gradient=.5,
           ddpm_mean_shift=mean.item()-base['mean'].item(), expected_ddpm_mean_shift=1/28,
           epsilon_shift=eps1.item()-eps0.item(), expected_epsilon_shift=-math.sqrt(.28)*.5,
           score_based_posterior_mean_shift=guided['mean'].item()-base['mean'].item(),
           boundary='Original helpers with constant manual epsilon. No full sampling chain or trained model.')

    clipped = diffusion.p_mean_variance(lambda x,t,**kw: th.full_like(x,-2),xt,t,clip_denoised=True,model_kwargs=kw)
    after = diffusion.condition_score(cond,clipped,xt,t,model_kwargs=kw)
    close(clipped['pred_xstart'].item(),1)
    close(after['pred_xstart'].item(),1+.28*.5/math.sqrt(.72))
    assert after['pred_xstart'].item()>1
    record('Score guidance can leave the range after initial x0 clipping', before=clipped['pred_xstart'].item(), after=after['pred_xstart'].item(),
           boundary='No second clip in original condition_score. This is not dynamic thresholding or a latent clipping recommendation.')

    rsp = load('guided/guided_diffusion/respace.py', {'space_timesteps','SpacedDiffusion','_WrappedModel'},
               {'GaussianDiffusion': gd['GaussianDiffusion']})
    uniform = sorted(rsp['space_timesteps'](10,'5'))
    ddim = sorted(rsp['space_timesteps'](10,'ddim5'))
    assert uniform==[0,2,4,7,9] and ddim==[0,2,4,6,8]
    try:
        rsp['space_timesteps'](1000,'250,0,0,0,0')
    except ValueError as exc:
        rejection = str(exc)
    else:
        raise AssertionError('Expected section-capacity rejection')
    record('Original respacing distinguishes section rounding from integer DDIM stride',
           num_training_steps=10, requested_steps=5, section_uniform=uniform, ddim_integer_stride=ddim,
           supplemental_example_rejection=rejection)

    args = dict(kwargs); args['betas']=np.array([.1,.2,.3,.4]); args['rescale_timesteps']=True
    spaced = rsp['SpacedDiffusion'](use_timesteps=[0,2,3], **args)
    model_times, classifier_times = [], []
    def spy_model(x,t,**kw):
        model_times.append(t.tolist()); return th.zeros_like(x)
    def spy_gradient(x,t,**kw):
        classifier_times.append(t.tolist()); return th.zeros_like(x)
    out = spaced.p_mean_variance(spy_model,xt,t,clip_denoised=False,model_kwargs={})
    spaced.condition_score(spy_gradient,out,xt,t,model_kwargs={})
    close(spaced.alphas_cumprod[1],.504,1e-12)
    assert model_times==classifier_times==[[500.]]
    record('Respaced denoiser and classifier receive the same original rescaled time',
           selected_original_indices=spaced.timestep_map, compact_index=1, original_index=2,
           original_num_steps=4, denoiser_times=model_times, classifier_times=classifier_times,
           compact_alpha_bar=spaced.alphas_cumprod.tolist())

    z = th.tensor(.5,dtype=DT,requires_grad=True)
    eps = .4*z
    clean = (z-.6*eps)/.8
    decoded = 2*(clean/.5)
    log_likelihood = -.5*(2.5-decoded)**2
    full_grad = th.autograd.grad(log_likelihood,z)[0]
    z2 = th.tensor(.5,dtype=DT,requires_grad=True)
    stopped = 2*((z2-.6*(.4*z2).detach())/.8/.5)
    approx_grad = th.autograd.grad(-.5*(2.5-stopped)**2,z2)[0]
    close(decoded,1.9,1e-12); close(full_grad,2.28,1e-12); close(approx_grad,3.,1e-12)
    record('Observation guidance changes when the denoiser Jacobian is dropped',
           z_t=.5,a_t=.8,b_t=.6,latent_scale=.5,epsilon_slope=.4,decoder_slope=2.,target=2.5,
           decoded=decoded.item(),full_input_gradient=full_grad.item(),stop_epsilon_gradient=approx_grad.item(),
           boundary='Original analytic scalar functions, not a trained denoiser/decoder or exact noisy observation likelihood.')
    report.update(passed=True,check_count=len(checks))
except Exception as exc:
    report.update(passed=False,check_count=len(checks),error=repr(exc),traceback=traceback.format_exc())
    raise
finally:
    OUT.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps(dict(output=ident(OUT),passed=report.get('passed'),checks=len(checks))))
