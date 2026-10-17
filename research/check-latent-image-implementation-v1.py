"""One-shot CPU probes of read source fragments and independent finite examples.

Source fragments are loaded from the ignored, checksum-pinned upstream snapshot.
No LPIPS/VGG constructor, checkpoint, image dataset, optimizer step or full model
is used. Upstream licenses and exact executed ranges are recorded in the result.
"""
from pathlib import Path
from datetime import datetime, timezone
from types import SimpleNamespace
import ast
import hashlib
import json
import math
import platform
import sys
import numpy as np
import torch
from torch import nn
# Isolated pure-Python dependency from the author's environment, no installation.
WHEEL=Path(__file__).resolve().parents[1]/'.references/multimodal-latent-image/implementation-v1/probe-deps/einops-0.3.0-py2.py3-none-any.whl'
assert hashlib.sha256(WHEEL.read_bytes()).hexdigest()=='a91c6190ceff7d513d74ca9fd701dfa6a1ffcdd98ea0ced14350197c07f75c73'
sys.path.insert(0,str(WHEEL))
import einops
from einops import rearrange

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-latent-image/implementation-v1'
OUT=ROOT/'research/latent-image-implementation-check-v1.json'
assert not OUT.exists()
DT=torch.float64
checks=[]; executed=[]
manifest=json.loads((ROOT/'research/manifests/multimodal-latent-image-implementation-v1.json').read_bytes())
inventory={r['path']:r for r in manifest['files']}


def ident(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def load(rel, names):
    p=BASE/rel;identity=ident(p);assert identity['sha256']==inventory[identity['path']]['sha256']
    tree=ast.parse(p.read_text(encoding='utf-8'));nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
    assert {n.name for n in nodes}==set(names)
    ns=dict(torch=torch,nn=nn,np=np,rearrange=rearrange)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),ns)
    executed.append(dict(source=identity,definitions=[dict(name=n.name,start=n.lineno,end=n.end_lineno) for n in nodes],scope='Only selected definitions; no module-level imports or model constructors'))
    return ns


def record(name, **evidence): checks.append(dict(name=name,passed=True,**evidence))


lp=load('taming/taming/modules/losses/lpips.py',{'normalize_tensor','spatial_average','ScalingLayer','NetLinLayer'})
u=torch.tensor([0.1,0.4,0.9],dtype=DT).view(1,3,1,1)
scaler=lp['ScalingLayer']().double()
actual=scaler(2*u-1)
expected=(u-torch.tensor([.485,.456,.406],dtype=DT).view(1,3,1,1))/torch.tensor([.229,.224,.225],dtype=DT).view(1,3,1,1)
assert torch.allclose(actual,expected,atol=2e-7,rtol=0)
record('RGB scaling contract',output=actual.flatten().tolist(),max_error=(actual-expected).abs().max().item(),boundary='Original buffers are float32 literals; comparison allows their rounding. Not a VGG run.')

f=torch.tensor([[[[3.,0.]],[[4.,2.]]]],dtype=DT,requires_grad=True)
g=torch.tensor([[[[0.,2.]],[[5.,0.]]]],dtype=DT)
nf,ng=lp['normalize_tensor'](f),lp['normalize_tensor'](g)
head=lp['NetLinLayer'](2,use_dropout=False).double()
with torch.no_grad(): head.model[0].weight.copy_(torch.tensor([.25,.75],dtype=DT).view(1,2,1,1))
head.requires_grad_(False)
d=lp['spatial_average'](head.model((nf-ng).square()))
assert d.shape==(1,1,1,1) and abs(d.item()-.56)<1e-9
d.sum().backward();assert f.grad.abs().sum()>0 and head.model[0].weight.grad is None
record('Channel-normalized weighted feature distance',value=d.item(),expected=.56,feature_gradient=f.grad.tolist(),calibration_weight_gradient=None,boundary='Synthetic two-channel features and manually chosen nonnegative coefficients; not a pretrained LPIPS score.')

a=torch.tensor([1.,0.],dtype=DT);b=torch.tensor([math.sqrt(.5),math.sqrt(.5)],dtype=DT);c=torch.tensor([0.,1.],dtype=DT)
dac=(a-c).square().sum().item();dab=(a-b).square().sum().item();dbc=(b-c).square().sum().item()
assert dac>dab+dbc
record('Squared feature distance need not satisfy triangle inequality',direct=dac,via_middle=dab+dbc,boundary='A finite mathematical counterexample, not a claim about particular pretrained image pairs.')

feature=nn.Linear(2,2,bias=False).double()
with torch.no_grad(): feature.weight.copy_(torch.diag(torch.tensor([2.,3.],dtype=DT)))
feature.requires_grad_(False).eval();x=torch.ones(2,dtype=DT,requires_grad=True)
feature(x).square().sum().backward()
assert torch.equal(x.grad,torch.tensor([8.,18.],dtype=DT)) and feature.weight.grad is None
with torch.no_grad(): y=feature(x)
assert not y.requires_grad
child=nn.Dropout().eval();parent=nn.Sequential(child);parent.train();assert child.training
record('Frozen weights, graph recording and module mode are distinct',input_gradient=x.grad.tolist(),weight_gradient=None,no_grad_output_requires_grad=False,parent_train_reenabled_child_dropout=True)

vq=load('taming/taming/modules/vqvae/quantize.py',{'VectorQuantizer2'})
vresults=[]
for legacy in (True,False):
    # Skip the upstream random initializer. Only the read forward method runs.
    q=vq['VectorQuantizer2'].__new__(vq['VectorQuantizer2']);nn.Module.__init__(q)
    q.n_e=3;q.e_dim=2;q.beta=.25;q.legacy=legacy;q.remap=None;q.sane_index_shape=True
    q.embedding=nn.Embedding.from_pretrained(torch.tensor([[0.,0.],[1.,0.],[0.,1.]],dtype=DT),freeze=False)
    z=torch.tensor([.6,.2],dtype=DT).view(1,2,1,1).requires_grad_()
    quant,loss,info=q(z);loss.backward()
    assert abs(loss.item()-.125)<1e-12 and info[2].item()==1
    ez=[-.4,.2] if legacy else [-.1,.05]
    eb=[.1,-.05] if legacy else [.4,-.2]
    assert torch.allclose(z.grad.flatten(),torch.tensor(ez,dtype=DT),atol=1e-12,rtol=0)
    assert torch.allclose(q.embedding.weight.grad[1],torch.tensor(eb,dtype=DT),atol=1e-12,rtol=0)
    vresults.append(dict(legacy=legacy,quantized=quant.flatten().tolist(),loss=loss.item(),encoder_gradient=z.grad.flatten().tolist(),selected_code_gradient=q.embedding.weight.grad[1].tolist()))
record('VQ legacy branch keeps forward value but changes gradient allocation',branches=vresults,reduction='Mean over both feature coordinates; earlier teaching example used a sum.',optimizer_steps=0)

rec=torch.ones((2,3,2,2),dtype=DT);p=torch.tensor([.2,.6],dtype=DT).view(2,1,1,1)
mean=(rec+p).mean().item();batch_sum=((rec+p).sum()/2).item()
assert abs(mean-1.4)<1e-12 and abs(batch_sum-16.8)<1e-12
record('Per-image perceptual value broadcasting and reduction',vq_mean=mean,kl_batch_mean_of_sum=batch_sum,ratio=batch_sum/mean,scalars_per_image=12)

adapt=load('taming/taming/modules/losses/vqperceptual.py',{'VQLPIPSWithDiscriminator','adopt_weight'})
theta=torch.tensor([.1,.2],dtype=DT,requires_grad=True)
nll=3*theta[0]+4*theta[1];adv=2*theta[1]
w=adapt['VQLPIPSWithDiscriminator'].calculate_adaptive_weight(SimpleNamespace(discriminator_weight=.5),nll,adv,last_layer=theta)
expected=.5*5/(2+1e-4)
assert abs(w.item()-expected)<1e-12 and not w.requires_grad
assert adapt['adopt_weight'](1.,49999,50000)==0. and adapt['adopt_weight'](1.,50000,50000)==1.
record('Adaptive weight uses norm ratio, stabilization, detached result and inclusive threshold',weight=w.item(),expected=expected,requires_grad=w.requires_grad,boundary='No discriminator model or optimizer was constructed.')

receptive_field=1;stride_product=1;rows=[]
for stride in (2,2,2,1,1):
    receptive_field+=3*stride_product;stride_product*=stride
    rows.append(dict(kernel=4,stride=stride,receptive_field=receptive_field,jump=stride_product))
assert receptive_field==70 and stride_product==8
record('Patch discriminator nominal convolution receptive field',layers=rows,boundary='Convolution-only interior dependency; training BatchNorm statistics couple batch and spatial positions, so this is not a strict complete train-mode dependency boundary.')

bad=load('ldm/ldm/modules/losses/vqperceptual.py',{'VQLPIPSWithDiscriminator'})
try:
    bad['VQLPIPSWithDiscriminator'].forward(None,None,None,None,0,0)
except NameError as exc:
    error=str(exc);assert "exists" in error
else: raise AssertionError('Expected unbound exists in pinned standalone source namespace')
record('Pinned LDM VQ loss has an unresolved first-call name',error=error,boundary='Isolated forward definition; original file imports also provide no exists binding. No entire LDM model instantiated; not evidence that other branches fail.')

ae=ast.parse((BASE/'ldm/ldm/models/autoencoder.py').read_text())
klass=next(n for n in ae.body if isinstance(n,ast.ClassDef) and n.name=='AutoencoderKL')
opt=next(n for n in klass.body if isinstance(n,ast.FunctionDef) and n.name=='configure_optimizers')
attrs=sorted({ast.unparse(n) for n in ast.walk(opt) if isinstance(n,ast.Attribute) and n.attr=='parameters'})
assert 'self.loss.logvar.parameters' not in attrs
expected_attrs=['self.decoder.parameters','self.encoder.parameters','self.loss.discriminator.parameters','self.post_quant_conv.parameters','self.quant_conv.parameters']
assert attrs==expected_attrs and 'logvar' not in ast.unparse(opt)
record('KL loss logvar is not in the pinned optimizer parameter lists',parameter_sources=attrs,boundary='Static AST of original configure_optimizers; no optimizer constructed. nn.Parameter alone does not establish optimization.')

report=dict(created_at=datetime.now(timezone.utc).isoformat(),source=ident(Path(__file__).resolve()),
    environment=dict(python=platform.python_version(),torch=torch.__version__,numpy=np.__version__,einops=einops.__version__,device='cpu',dtype='float64',isolated_dependency=ident(WHEEL)),
    executed_fragments=executed,upstream_license_files=[ident(BASE/p) for p in ['ldm/LICENSE','taming/License.txt','lpips/LICENSE']],
    checks=checks,check_count=len(checks),passed=True,weights_downloaded=False,image_dataset_downloaded=False,
    full_lpips_or_image_model_run=False,optimizer_steps=0,training=False,old_checks_rerun=False)
OUT.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(dict(output=ident(OUT),checks=len(checks),passed=True,optimizer_steps=0,full_model_run=False)))
