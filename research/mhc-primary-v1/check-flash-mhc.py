"""Bounded AST execution of two fixed upstream classes; synthetic CPU tensors only."""
from __future__ import annotations
import ast, hashlib, itertools, json, platform, time
from pathlib import Path
from types import SimpleNamespace
import torch
import torch.nn as nn
import torch.nn.functional as F
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
source=R/'.references/glm53-primary-v1/transformers/modeling_glm5_next.py'
source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
assert source_sha=='7870e7ce6ca477d26de3ec79b31d41553b75a09a726c661f04c2e26e790bdf36'
names=['Glm5NextTextUnweightedRMSNorm','Glm5NextTextHyperConnection']
tree=ast.parse(source.read_text(encoding='utf-8'))
nodes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name in names]
assert [n.name for n in nodes]==names
scope={'torch':torch,'nn':nn,'F':F,'Glm5NextTextConfig':SimpleNamespace}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),'exec'),scope)
torch.set_num_threads(1);rng=torch.Generator().manual_seed(135)

def reference(x,fn,base,scale,n,steps,eps,normeps):
    flat=x.reshape(1,3,-1)
    norm=flat / (flat.square().sum(-1,keepdim=True)/flat.shape[-1]+normeps).sqrt()
    z=norm @ fn.T
    pre=(z[...,:n]*scale[0]+base[:n]).sigmoid()+eps
    post=2*(z[...,n:2*n]*scale[1]+base[n:2*n]).sigmoid()
    logits=(z[...,2*n:]*scale[2]+base[2*n:]).reshape(1,3,n,n)
    raw=(logits-logits.max(-1,keepdim=True).values).exp()
    comb=raw/raw.sum(-1,keepdim=True)+eps
    # Explicit per-column / per-row denominators, retaining the autograd graph.
    def columns(a):
        return torch.stack([a[...,j]/(sum(a[...,i,j] for i in range(n))+eps).unsqueeze(-1)
                            for j in range(n)],dim=-1)
    def rows(a):
        return torch.stack([a[...,i,:]/(sum(a[...,i,j] for j in range(n))+eps).unsqueeze(-1)
                            for i in range(n)],dim=-2)
    comb=columns(comb)
    for _ in range(steps-1):comb=columns(rows(comb))
    collapsed=sum(pre[...,i,None]*x[...,i,:] for i in range(n))
    return post,comb,collapsed

start=time.perf_counter();records=[];backwards=0
for n,steps,amplitude in itertools.product([2,4],[1,20],[.1,1.,3.]):
    cfg=SimpleNamespace(hc_mult=n,hc_sinkhorn_iters=steps,hc_eps=1e-6,rms_norm_eps=1e-6,hidden_size=8)
    layer=scope[names[1]](cfg)
    # Every torch.empty parameter is initialized explicitly; no checkpoint is loaded.
    with torch.no_grad():
        layer.fn.copy_(torch.randn(layer.fn.shape,generator=rng)*amplitude/(n*8)**.5)
        layer.base.copy_(torch.randn(layer.base.shape,generator=rng)*amplitude)
        layer.scale.copy_(torch.tensor([.4,.6,.8]))
    x=torch.randn((1,3,n,8),generator=rng,requires_grad=True)
    inputs=[x,layer.fn,layer.base,layer.scale]
    copied=[v.detach().clone().requires_grad_() for v in inputs]
    actual=layer(x)
    expected=reference(*copied,n,steps,cfg.hc_eps,cfg.rms_norm_eps)
    weights=[torch.randn(v.shape,generator=rng) for v in actual]
    errors=[]
    for a,b in zip(actual,expected):
        torch.testing.assert_close(a,b,rtol=2e-5,atol=2e-6)
        errors.append(float((a-b).abs().max().detach()))
    ga=torch.autograd.grad(sum((v*w).sum() for v,w in zip(actual,weights)),inputs);backwards+=1
    gb=torch.autograd.grad(sum((v*w).sum() for v,w in zip(expected,weights)),copied);backwards+=1
    gradient_errors=[]
    for a,b in zip(ga,gb):
        torch.testing.assert_close(a,b,rtol=2e-4,atol=5e-6)
        gradient_errors.append(float((a-b).abs().max()))
    with torch.no_grad():
        comb=actual[1]
        transposed=torch.matmul(comb.transpose(-1,-2),x)
        explicit=torch.stack([sum(comb[...,i,j,None]*x[...,i,:] for i in range(n)) for j in range(n)],dim=-2)
        torch.testing.assert_close(transposed,explicit,rtol=2e-5,atol=2e-6)
        records.append({'streams':n,'iterations':steps,'synthetic_logit_amplitude':amplitude,
          'forward_max_abs_errors':errors,'gradient_max_abs_errors_input_fn_base_scale':gradient_errors,
          'comb_row_error':float((comb.sum(-1)-1).abs().max()),
          'comb_column_error':float((comb.sum(-2)-1).abs().max()),
          'transpose_mixing_max_abs_error':float((transposed-explicit).abs().max())})
assert len(records)==12 and backwards==24
report={'source_path':source.relative_to(R).as_posix(),'source_sha256':source_sha,
 'upstream_classes':names,'executed_class_ranges':[[n.lineno,n.end_lineno] for n in nodes],
 'synthetic_seed':135,'torch':torch.__version__,'python':platform.python_version(),'device':'cpu','dtype':'float32',
 'cases':records,'upstream_hyperconnection_forward_calls':12,'original_reference_forward_calls':12,
 'autograd_grad_calls':backwards,'compared_gradient_tensors':48,'optimizer_steps':0,'GPU_calls':0,
 'full_model_calls':0,'tokenizer_calls':0,'real_weights_loaded':False,'cache_path_executed':False,
 'decoder_executed':False,'elapsed_seconds':time.perf_counter()-start}
out=D/'flash-mhc-checks.json';assert not out.exists()
out.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'cases':12,'reverse_passes':backwards,
 'max_forward_error':max(max(r['forward_max_abs_errors']) for r in records),
 'max_gradient_error':max(max(r['gradient_max_abs_errors_input_fn_base_scale']) for r in records)}))
