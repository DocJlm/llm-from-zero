"""Root review: separate SDPA/NumPy/finite-difference paths; no model weights."""
from pathlib import Path
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/35-kimi-k3'
sys.path.insert(0, str(LAB))
from k3_arithmetic import MLAInputs, compressed_mla, depth_attention

torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
manifest = json.loads((ROOT / 'research/reading/kimi-k3-topic-freeze.json').read_text(encoding='utf-8'))
for row in manifest['files']:
    p = ROOT / row['path']
    assert hashlib.sha256(p.read_bytes()).hexdigest() == row['sha256'], row['path']
    assert p.stat().st_size == row['bytes']

generator = torch.Generator().manual_seed(60335)
cases = []
for heads, time, rank, content, shared, value in [(1, 1, 3, 2, 1, 4), (2, 5, 3, 4, 2, 1), (3, 7, 2, 1, 3, 5)]:
    shapes = [(time, rank), (time, shared), (heads, time, content), (heads, time, shared),
              (heads, rank, content), (heads, rank, value), (heads, time, value)]
    x = MLAInputs(*(torch.randn(s, generator=generator, dtype=torch.float64).requires_grad_() for s in shapes))
    for causal in [False, True]:
        # A different attention implementation consumes concatenated actual Q/K.
        q = torch.cat([x.query_content, x.query_shared], -1)
        k = torch.cat([torch.stack([x.latent @ w for w in x.key_up]), x.shared.expand(heads, -1, -1)], -1)
        v = torch.stack([x.latent @ w for w in x.value_up])
        oracle = F.scaled_dot_product_attention(q, k, v, is_causal=causal, dropout_p=0.) * x.gate_logits.sigmoid()
        result = compressed_mla(x, causal)[2]
        err = float((result - oracle).detach().abs().max())
        ga = torch.autograd.grad(result.square().sum(), tuple(vars(x).values()), retain_graph=True)
        gb = torch.autograd.grad(oracle.square().sum(), tuple(vars(x).values()), retain_graph=True)
        grad_err = max(float((a-b).abs().max()) for a,b in zip(ga,gb))
        assert err < 3e-12 and grad_err < 2e-11
        cases.append({'shape_H_T_R_Dc_Ds_Dv': [heads,time,rank,content,shared,value], 'causal': causal,
                      'SDPA_output_error': err, 'SDPA_gradient_error': grad_err})

# NumPy independently normalizes and loops over each token and source. Central
# differences verify every coordinate of sources, query and learned gain.
rng = np.random.default_rng(60335)
arrays = [rng.normal(size=(4,3,2)), rng.normal(size=2), rng.normal(size=2)]
def objective(sources, query, gain):
    output = []
    for token in range(sources.shape[1]):
        scores = []
        for source in sources[:,token]:
            norm = math.sqrt(sum(float(v*v) for v in source) / len(source) + 1e-5)
            scores.append(sum(float(source[d]*query[d]*gain[d])/norm for d in range(len(source))))
        exps = [math.exp(score-max(scores)) for score in scores]
        output.append([sum(e*float(s[d]) for e,s in zip(exps,sources[:,token]))/sum(exps) for d in range(2)])
    return np.asarray(output)
inputs = [torch.tensor(a, dtype=torch.float64, requires_grad=True) for a in arrays]
got = depth_attention(*inputs)[0]
oracle = objective(*arrays)
np_error = float(np.max(np.abs(got.detach().numpy()-oracle)))
grads = torch.autograd.grad(got.square().sum(), inputs)
fd_errors = []
for a, grad in zip(arrays, grads):
    fd = np.zeros_like(a)
    for index in np.ndindex(a.shape):
        old = float(a[index]); step = 1e-5
        a[index] = old + step
        plus = float(np.square(objective(*arrays)).sum())
        a[index] = old - step
        minus = float(np.square(objective(*arrays)).sum())
        a[index] = old
        fd[index] = (plus-minus)/(2*step)
    fd_errors.append(float(np.max(np.abs(fd-grad.numpy()))))
assert np_error < 2e-12 and max(fd_errors) < 2e-8

tests = subprocess.run([sys.executable, '-X','utf8', str(LAB/'check_examples.py')], capture_output=True,text=True,encoding='utf-8',cwd=ROOT)
assert tests.returncode == 0 and 'Ran 24 tests' in tests.stderr, tests.stderr
with tempfile.TemporaryDirectory(prefix='llm0-k3-root-') as folder:
    command = [sys.executable,'-X','utf8',str(LAB/'run_lab.py')]
    run = subprocess.run(command, cwd=folder,capture_output=True,text=True,encoding='utf-8')
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout) == json.loads((LAB/'validation/default/report.json').read_text(encoding='utf-8'))
    target = Path(folder)/'new'
    saved = subprocess.run(command+['--out',str(target)], cwd=folder,capture_output=True,text=True,encoding='utf-8')
    assert saved.returncode == 0, saved.stderr
    before = (target/'report.json').read_bytes()
    refusal = subprocess.run(command+['--out',str(target)], cwd=folder,capture_output=True,text=True,encoding='utf-8')
    assert refusal.returncode != 0 and 'FileExistsError' in refusal.stderr
    assert (target/'report.json').read_bytes() == before

report = {'date':'2026-09-20','freeze_files_verified':len(manifest['files']), 'seed':60335,
          'MLA_independent_SDPA_cases':cases, 'AttnRes_numpy_output_error':np_error,
          'AttnRes_finite_difference_errors_source_query_gain':fd_errors,
          'author_tests':{'exit_code':tests.returncode,'output':tests.stdout+tests.stderr},
          'foreign_cwd_matches_saved_report':True,'refuse_overwrite_preserves_bytes':True,
          'scope':'CPU float64 small arithmetic only; no K3 weights, FLA, BF16 kernels or production cache.'}
(ROOT/'research/kimi-k3-root-independent-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
