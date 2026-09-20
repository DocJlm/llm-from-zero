"""Root checks: frozen inputs, independent complex RoPE + SDPA, whole CLI report."""
from pathlib import Path
from hashlib import sha256
import json
import math
import subprocess
import sys
import tempfile

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/43-attention-positions'
sys.path.insert(0, str(LAB))
import attention_positions as ap

torch.set_num_threads(1)
freeze = json.loads((ROOT/'research/reading/attention-positions-delivery-sha.json').read_text(encoding='utf-8'))
for row in freeze['files']:
    assert sha256((ROOT/row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
sources = json.loads((ROOT/'research/reading/attention-positions-source-manifest.json').read_text(encoding='utf-8'))['sources']
for row in sources:
    assert sha256((ROOT/row['path']).read_bytes()).hexdigest() == row['sha256']


def reference(x, weights, shape):
    """No calls to the lab's projection, RoPE, mask, grouping or core functions."""
    batch, length, width = x.shape
    queries, keys, values = [], [], []
    phase = torch.tensor([[t * shape.rope_base**(-2*j/shape.key_width) / shape.rope_scale
                           for j in range(shape.key_width//2)] for t in range(length)], dtype=torch.float64)
    phase = torch.polar(torch.ones_like(phase), phase)
    for head in range(shape.query_heads):
        group = head // (shape.query_heads // shape.kv_heads)
        q = x @ weights['q'][head*shape.key_width:(head+1)*shape.key_width].T
        k = x @ weights['k'][group*shape.key_width:(group+1)*shape.key_width].T
        v = x @ weights['v'][group*shape.value_width:(group+1)*shape.value_width].T
        q = torch.view_as_real(torch.view_as_complex(q.reshape(batch,length,-1,2).contiguous()) * phase).flatten(-2)
        k = torch.view_as_real(torch.view_as_complex(k.reshape(batch,length,-1,2).contiguous()) * phase).flatten(-2)
        queries.append(q); keys.append(k); values.append(v)
    output = F.scaled_dot_product_attention(torch.stack(queries,1),torch.stack(keys,1),torch.stack(values,1),is_causal=True)
    return output.transpose(1,2).reshape(batch,length,-1) @ weights['o'].T


config = json.loads((LAB/'config.json').read_text(encoding='utf-8'))
cases = []
for groups in (1,2,4):
    for scale in (1.,2.):
        local = dict(config, kv_heads=groups, rope_scale=scale)
        raw_x, raw_w, shape = ap.make_inputs(local)
        xa = raw_x.clone().requires_grad_(True)
        xb = raw_x.clone().requires_grad_(True)
        xc = raw_x.clone().requires_grad_(True)
        wa = {k:v.clone().requires_grad_(True) for k,v in raw_w.items()}
        wb = {k:v.clone().requires_grad_(True) for k,v in raw_w.items()}
        wc = {k:v.clone().requires_grad_(True) for k,v in raw_w.items()}
        ya = ap.forward(xa,wa,shape)[0]
        yb = reference(xb,wb,shape)
        yc = ap.chunked(xc,wc,shape,config['chunks'])[0]
        for y in (ya,yb,yc):
            (y.square().sum()+.3*y[...,1].sum()).backward()
        torch.testing.assert_close(ya,yb,atol=2e-14,rtol=1e-13)
        torch.testing.assert_close(ya,yc,atol=2e-14,rtol=1e-13)
        gradient_errors = {}
        for name,a,b,c in [('input',xa,xb,xc)]+[(k,wa[k],wb[k],wc[k]) for k in wa]:
            torch.testing.assert_close(a.grad,b.grad,atol=2e-13,rtol=1e-12)
            torch.testing.assert_close(a.grad,c.grad,atol=2e-13,rtol=1e-12)
            gradient_errors[name] = {'sdpa':(a.grad-b.grad).abs().max().item(), 'chunked':(a.grad-c.grad).abs().max().item()}
        cases.append({'kv_heads':groups,'scale':scale,'output_error':(ya-yb).abs().max().item(),'gradients':gradient_errors})

with tempfile.TemporaryDirectory(prefix='root-lab43-') as work:
    destination = Path(work)/'fresh'
    command = [sys.executable,'-X','utf8',str(LAB/'attention_positions.py'),'--output',str(destination)]
    run = subprocess.run(command,cwd=work,capture_output=True,text=True,encoding='utf-8',check=True)
    saved = json.loads((destination/'report.json').read_text(encoding='utf-8'))
    official = json.loads((LAB/'runs/2026-09-20-cpu-v1/report.json').read_text(encoding='utf-8'))
    assert saved == official
    before = (destination/'report.json').read_bytes()
    refused = subprocess.run(command,cwd=work,capture_output=True,text=True,encoding='utf-8')
    assert refused.returncode == 2 and (destination/'report.json').read_bytes() == before

# A root check of the specific printed interpolation constant, not a model quality claim.
actual = 1-math.cos(.5)
printed = 2/(32*math.log(10000))
assert printed < actual <= .125
result = {'status':'passed','date':'2026-09-20','frozen_files':len(freeze['files']),
          'pdfs':len(sources),'independent_complex_rope_sdpa_cases':cases,
          'foreign_cwd_whole_report_equal':True,'existing_output_refused_unchanged':True,
          'pi_specific_counterexample':{'actual':actual,'printed':printed,'second_derivative_bound':.125},
          'scope':'CPU float64 only; no model training, quality evaluation or GPU measurement'}
with (ROOT/'research/attention-positions-root-independent.json').open('x',encoding='utf-8') as f:
    json.dump(result,f,ensure_ascii=False,indent=2)
print(json.dumps(result,ensure_ascii=False,indent=2))
