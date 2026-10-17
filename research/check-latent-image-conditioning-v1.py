"""Fixed tiny conditioning components; no pretrained model or full UNet run."""
from pathlib import Path
from datetime import datetime, timezone
from inspect import isfunction
from types import SimpleNamespace
import ast
import hashlib
import json
import math
import platform
import sys
import torch
from torch import nn, einsum
import torch.nn.functional as F

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-latent-image'
OUT=ROOT/'research/latent-image-conditioning-check-v1.json'
assert not OUT.exists()
wheel=BASE/'implementation-v1/probe-deps/einops-0.3.0-py2.py3-none-any.whl'
assert hashlib.sha256(wheel.read_bytes()).hexdigest()=='a91c6190ceff7d513d74ca9fd701dfa6a1ffcdd98ea0ced14350197c07f75c73'
sys.path.insert(0,str(wheel))
import einops
from einops import rearrange, repeat

DT=torch.float64;checks=[];definitions=[]
inventory={r['path']:r for name in ['implementation','condition-deps'] for r in json.loads((ROOT/f'research/manifests/multimodal-latent-image-{name}-v1.json').read_bytes())['files']}


def ident(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def load(rel,names,extra=None,klass=None):
    p=BASE/rel;identity=ident(p);assert identity['sha256']==inventory[identity['path']]['sha256']
    tree=ast.parse(p.read_text(encoding='utf-8'));body=tree.body
    if klass:body=next(n for n in body if isinstance(n,ast.ClassDef) and n.name==klass).body
    nodes=[n for n in body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
    assert {n.name for n in nodes}==set(names)
    ns=dict(torch=torch,nn=nn,F=F,einsum=einsum,rearrange=rearrange,repeat=repeat,isfunction=isfunction,math=math)
    ns.update(extra or {})
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),ns)
    definitions.append(dict(source=identity,parent_class=klass,loaded_definitions=[dict(name=n.name,start=n.lineno,end=n.end_lineno) for n in nodes],boundary='Loaded definition ranges are not a claim that all branches executed.'))
    return ns


def record(name,**evidence):checks.append(dict(name=name,passed=True,**evidence))


util=load('implementation-v1/ldm/ldm/modules/diffusionmodules/util.py',{'checkpoint','CheckpointFunction'})
attn=load('implementation-v1/ldm/ldm/modules/attention.py',{'exists','default','GEGLU','FeedForward','zero_module','Normalize','CrossAttention','BasicTransformerBlock','SpatialTransformer'},extra={'checkpoint':util['checkpoint']})
core=attn['CrossAttention'](query_dim=2,context_dim=4,heads=1,dim_head=2,dropout=0.).double().eval()
with torch.no_grad():
    core.to_q.weight.copy_(torch.eye(2,dtype=DT))
    core.to_k.weight.copy_(torch.tensor([[1,0,0,0],[0,1,0,0]],dtype=DT))
    core.to_v.weight.copy_(torch.tensor([[0,0,1,0],[0,0,0,1]],dtype=DT))
    core.to_out[0].weight.copy_(torch.eye(2,dtype=DT));core.to_out[0].bias.zero_()
x=torch.tensor([[[math.sqrt(2)*math.log(2),0],[0,math.sqrt(2)*math.log(2)]]],dtype=DT)
context=torch.tensor([[[1.,0.,1.,0.],[0.,1.,0.,2.],[1.,1.,-1.,1.]]],dtype=DT)
out=core(x,context)
weights=torch.tensor([[[.4,.2,.4],[.2,.4,.4]]],dtype=DT)
oracle=torch.tensor([[[0.,.8],[-.2,1.2]]],dtype=DT)
assert out.shape==(1,2,2) and torch.allclose(out,oracle,atol=1e-12,rtol=0)
record('Two image queries read three four-dimensional condition vectors',query_shape=list(x.shape),context_shape=list(context.shape),exact_attention=weights.tolist(),output=out.detach().tolist(),expected=oracle.tolist(),boundary='Original CrossAttention with manual projections and features; these are not word embeddings from a trained model.')

permutation=torch.tensor([2,0,1]);paired=core(x,context[:,permutation])
assert torch.allclose(paired,out,atol=1e-12,rtol=0)
record('Joint permutation of encoded keys and values leaves the result unchanged',permutation=permutation.tolist(),max_error=(paired-out).abs().max().item(),boundary='Reorders encoded condition rows, not words before text encoding.')

pos=load('condition-deps-v1/ldm/modules/x_transformer.py',{'AbsolutePositionalEmbedding'})
position=pos['AbsolutePositionalEmbedding'](4,3).double()
with torch.no_grad():position.emb.weight.copy_(torch.tensor([[.5,0,0,0],[0,.25,0,0],[-.25,-.5,0,0]],dtype=DT))
encoded=context+position(context);token_reordered=context[:,permutation]+position(context)
before=core(x,encoded);after=core(x,token_reordered)
assert (before-after).abs().max()>.01
record('Changing token order before adding positions is a different operation',original=before.detach().tolist(),reordered=after.detach().tolist(),max_difference=(before-after).abs().max().item(),boundary='Manual token and positional vectors plus the original positional lookup; no complete text Transformer.')

mask=torch.tensor([[True,True,False]])
masked=core(x,context,mask=mask);expected=torch.tensor([[[2/3,2/3],[1/3,4/3]]],dtype=DT)
assert torch.allclose(masked,expected,atol=1e-12,rtol=0)
all_masked=core(x,context,mask=torch.zeros_like(mask));bad_expected=torch.tensor([[[0.,1.],[0.,1.]]],dtype=DT)
assert torch.allclose(all_masked,bad_expected,atol=1e-12,rtol=0)
record('Partial masking renormalizes but all-False rows do not become zero',partial=masked.detach().tolist(),all_false=all_masked.detach().tolist(),boundary='Observed behavior of the pinned finite-negative mask. Future lab validation must reject an empty allowed-key set.')

classes=load('implementation-v1/ldm/ldm/modules/encoders/modules.py',{'ClassEmbedder'})
class_encoder=classes['ClassEmbedder'](embed_dim=4,n_classes=2,key='class_label').double()
with torch.no_grad():class_encoder.embedding.weight.copy_(context[0,:2])
query=x.clone().requires_grad_();one=class_encoder({'class_label':torch.tensor([1])})
single=core(query,one)
assert torch.allclose(single,torch.tensor([[[0.,2.],[0.,2.]]],dtype=DT))
gq,gk,gv,gembed=torch.autograd.grad(single.sum(),(query,core.to_k.weight,core.to_v.weight,class_encoder.embedding.weight))
assert torch.count_nonzero(gq)==0 and torch.count_nonzero(gk)==0 and torch.count_nonzero(gv)>0 and torch.count_nonzero(gembed)>0
record('One class token has weight one while still changing the value branch',class_context_shape=list(one.shape),output=single.detach().tolist(),query_gradient=gq.tolist(),key_weight_gradient=gk.tolist(),class_embedding_gradient=gembed.tolist(),boundary='This attention branch alone is independent of queries for M=1; residual/self-attention/UNet image paths are not removed.')

with torch.random.fork_rng(devices=[]):
    torch.manual_seed(41)
    spatial=attn['SpatialTransformer'](in_channels=32,n_heads=1,d_head=2,depth=1,context_dim=4).double().eval()
sx=(torch.arange(64,dtype=DT)/63).view(1,32,1,2).requires_grad_();sc=context.clone().requires_grad_()
sy=spatial(sx,sc);assert torch.equal(sy,sx)
sy.square().mean().backward()
assert torch.allclose(sx.grad,2*sx.detach()/64,atol=1e-12,rtol=0)
assert torch.count_nonzero(sc.grad)==0 and spatial.proj_out.weight.grad.norm()>0
assert all(p.grad is None or torch.count_nonzero(p.grad)==0 for p in spatial.transformer_blocks.parameters())
record('Zero output projection gives an identity residual at initialization',input_shape=list(sx.shape),output_equals_input=True,condition_gradient_nonzero=int(torch.count_nonzero(sc.grad)),projection_weight_gradient_norm=spatial.proj_out.weight.grad.norm().item(),inner_gradients_zero=True,boundary='One tiny original SpatialTransformer block including its original custom checkpoint backward; no UNet or trained conditioning model, no optimizer step.')

wrapper=load('implementation-v1/ldm/ldm/models/diffusion/ddpm.py',{'forward'},klass='DiffusionWrapper')
class Spy:
    def __init__(self):self.calls=[]
    def __call__(self,x,t,**kwargs):
        self.calls.append(dict(image_shape=list(x.shape),extra_shapes={k:list(v.shape) for k,v in kwargs.items()}));return x
image=torch.zeros((1,2,1,2),dtype=DT);aligned=torch.ones((1,3,1,2),dtype=DT);t=torch.tensor([3]);spy=Spy()
for key in ['concat','crossattn','hybrid']:
    wrapper['forward'](SimpleNamespace(conditioning_key=key,diffusion_model=spy),image,t,c_concat=[aligned],c_crossattn=[context[:,:2],context[:,2:]])
assert spy.calls==[dict(image_shape=[1,5,1,2],extra_shapes={}),dict(image_shape=[1,2,1,2],extra_shapes={'context':[1,3,4]}),dict(image_shape=[1,5,1,2],extra_shapes={'context':[1,3,4]})]
record('Spatial and sequence conditioning obey different concatenation axes',calls=spy.calls,boundary='Original dispatch method with a shape recorder replacing the denoising network.')

report=dict(created_at=datetime.now(timezone.utc).isoformat(),source=ident(Path(__file__).resolve()),environment=dict(python=platform.python_version(),torch=torch.__version__,einops=einops.__version__,device='cpu',dtype='float64',dependency=ident(wheel)),
    loaded_source_definitions=definitions,checks=checks,check_count=len(checks),passed=True,complete_models_instantiated=False,pretrained_weights_or_datasets=False,optimizer_steps=0,training=False,old_check_scripts_rerun=False)
OUT.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(dict(output=ident(OUT),checks=len(checks),passed=True,full_model=False)))
