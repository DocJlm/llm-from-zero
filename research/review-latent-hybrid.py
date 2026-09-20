"""Root review: independent complex RoPE + SDPA and new shapes/weights, no training."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import subprocess

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/44-latent-hybrid'
sys.path.insert(0, str(LAB))
import latent
import hybrid

torch.set_num_threads(1)
DTYPE = torch.float64

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def rotate_complex(x, positions):
    width = x.shape[-1]
    pairs = torch.view_as_complex(x.reshape(*x.shape[:-1], width // 2, 2).contiguous())
    angles = torch.tensor(positions, dtype=DTYPE)[:, None] / (10000 ** (torch.arange(width // 2, dtype=DTYPE) * 2 / width))
    phase = torch.polar(torch.ones_like(angles), angles)
    return torch.view_as_real(pairs * phase).flatten(-2)

def mla_reference(x, w, d):
    b, t, _ = x.shape
    a = F.linear(x, w['down'])
    c = a / torch.sqrt(torch.linalg.vector_norm(a, dim=-1, keepdim=True).square() / d.latent + d.epsilon) * w['gain']
    qc = F.linear(x, w['query_content']).unflatten(-1, (d.heads, d.content)).transpose(1, 2)
    qr = F.linear(x, w['query_rotary']).unflatten(-1, (d.heads, d.rotary)).transpose(1, 2)
    qr = rotate_complex(qr, range(t))
    kr = rotate_complex(F.linear(x, w['key_rotary']), range(t))
    outputs = []
    for h in range(d.heads):
        q = torch.cat([qc[:, h], qr[:, h]], -1)
        k = torch.cat([F.linear(c, w['key_up'][h]), kr], -1)
        v = F.linear(c, w['value_up'][h])
        outputs.append(F.scaled_dot_product_attention(q, k, v, is_causal=True))
    return F.linear(torch.cat(outputs, -1), w['output'])

def hybrid_reference(x, weights, pattern, window, documents, leak=False):
    length = x.shape[1]
    phases = []
    for t in range(length):
        phases.append(0 if t == 0 or documents[t] != documents[t-1] else phases[-1] + 1)
    result = x
    for kind, w in zip(pattern, weights, strict=True):
        q = rotate_complex(F.linear(result, w['query']), phases)
        k = rotate_complex(F.linear(result, w['key']), phases)
        v = F.linear(result, w['value'])
        mask = torch.tensor([[j <= i and (kind == 'G' or j >= i-window+1)
                              and (documents[i] == documents[j] or (leak and kind == 'G'))
                              for j in range(length)] for i in range(length)])
        value = F.scaled_dot_product_attention(q, k, v, attn_mask=mask)
        result = result + F.linear(value, w['output'])
    return result

def compare(reference, candidate, x, weights, coefficients):
    def evaluate(fn):
        z = x.detach().clone().requires_grad_(True)
        ws = [{k:v.detach().clone().requires_grad_(True) for k,v in w.items()} for w in weights]
        output = fn(z, ws)
        loss = (output.square() * coefficients + output * coefficients.flip(-1)).sum()
        parameters = [z] + [v for w in ws for v in w.values()]
        gradients = torch.autograd.grad(loss, parameters)
        return output.detach(), gradients
    expected, eg = evaluate(reference)
    actual, ag = evaluate(candidate)
    output_error = (expected-actual).abs().max().item()
    gradient_error = max((a-b).abs().max().item() for a,b in zip(eg, ag, strict=True))
    assert output_error < 2e-12, output_error
    assert gradient_error < 2e-10, gradient_error
    return dict(output_error=output_error, all_input_parameter_gradient_error=gradient_error,
                gradient_tensors=len(eg))

def main():
    manifest = ROOT / 'research/reading/latent-hybrid-delivery-sha.json'
    package = json.loads(manifest.read_text(encoding='utf8'))
    for file in package['files']:
        assert sha(ROOT/file['path']) == file['sha256'], file['path']
    config = json.loads((LAB/'config.json').read_text(encoding='utf8'))
    generator = torch.Generator().manual_seed(9823)
    rand = lambda *shape: torch.randn(*shape, dtype=DTYPE, generator=generator) * .2
    mla_rows = []
    for name, cfg in [('author', config['mla']), ('new_shapes', dict(batch=2,length=9,width=8,heads=3,latent=5,content=3,rotary=4,value=4,epsilon=2e-5,gain=[-.7,.3,1.2,1.5,.8]))]:
        x, w, d = latent.make_inputs(cfg, 20260920 if name == 'author' else 77)
        coefficients = rand(*x.shape)
        chunks = [3,2,1,1] if name == 'author' else [2,4,3]
        for mode in ['expanded','absorbed','output_absorbed']:
            result = compare(lambda z,ws: mla_reference(z,ws[0],d),
                             lambda z,ws: latent.cached(z,ws[0],d,chunks,mode)[0], x, [w], coefficients)
            mla_rows.append(dict(case=name, mode=mode, chunks=chunks, dimensions=d.__dict__, **result))
    x = rand(2,9,6)
    all_weights = [dict(query=rand(4,6),key=rand(4,6),value=rand(3,6),output=rand(6,3)) for _ in range(3)]
    coefficients = rand(*x.shape)
    docs = [0,0,0,0,0,1,1,1,1]
    hybrid_rows = []
    for pattern in ['LL','GL','LG','GG','LLL']:
        weights = all_weights[:len(pattern)]
        for leak in [False,True]:
            for policy in ['full','compact']:
                result = compare(lambda z,ws: hybrid_reference(z,ws,pattern,4,docs,leak),
                                 lambda z,ws: hybrid.run(z,ws,pattern,4,docs,[2,4,3],policy,leak)[0], x, weights, coefficients)
                hybrid_rows.append(dict(pattern=pattern,leak_global=leak,policy=policy,**result))
    # Every output channel, independently: cross-document and future derivatives must vanish.
    small = rand(1,9,6).requires_grad_(True)
    full_jac = torch.autograd.functional.jacobian(lambda z: hybrid.run(z,all_weights[:2],'GL',4,docs,[2,4,3],'compact')[0], small)
    forbidden_max = 0.
    for t in range(9):
        for j in range(9):
            if j > t or docs[t] != docs[j]:
                forbidden_max = max(forbidden_max, full_jac[0,t,:,0,j,:].abs().max().item())
    assert forbidden_max == 0
    with tempfile.TemporaryDirectory(prefix='llm0-root-lab44-') as temp:
        command = [sys.executable,'-X','utf8',str(LAB/'run.py'),'--output','new-result']
        first = subprocess.run(command,cwd=temp,capture_output=True,text=True,encoding='utf8')
        assert first.returncode == 0, first.stderr
        path = Path(temp)/'new-result/report.json'
        actual = json.loads(path.read_text(encoding='utf8'))
        expected = json.loads((LAB/'runs/2026-09-20-cpu-v1/report.json').read_text(encoding='utf8'))
        assert actual == expected, 'Full JSON differs'
        original = path.read_bytes()
        second = subprocess.run(command,cwd=temp,capture_output=True,text=True,encoding='utf8')
        assert second.returncode != 0 and 'already exists' in second.stderr
        assert original == path.read_bytes()
    result = dict(status='passed',manifest_sha256=sha(manifest),author_files_verified=len(package['files']),
                  root_script_sha256=sha(Path(__file__)),mla=mla_rows,hybrid=hybrid_rows,
                  full_output_channel_jacobian_forbidden_max=forbidden_max,
                  foreign_cwd_full_json_equal=True,existing_output_refused_without_change=True,
                  reference='Independent complex multiplication for RoPE and PyTorch SDPA, new dimensions/weights/objective. No main mask or projection helpers used in references.',
                  scope='CPU numerical mechanisms only; no task training, GPU or performance claims.')
    target=ROOT/'research/latent-hybrid-root-independent.json'
    with target.open('x',encoding='utf8') as output: json.dump(result,output,ensure_ascii=False,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ('mla','hybrid')},ensure_ascii=False))
    print(json.dumps(dict(mla_cases=len(mla_rows),hybrid_cases=len(hybrid_rows),
                         max_output_error=max(r['output_error'] for r in mla_rows+hybrid_rows),
                         max_gradient_error=max(r['all_input_parameter_gradient_error'] for r in mla_rows+hybrid_rows))))

if __name__=='__main__': main()
