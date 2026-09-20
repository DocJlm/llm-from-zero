"""Independent acceptance arithmetic; no author records are overwritten."""
from pathlib import Path
import cmath
import hashlib
import importlib.util
import json
import math
import subprocess
import sys
import tempfile

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/33-kimi-k2'
manifest = json.loads((ROOT / 'research/reading/kimi-k2-topic-freeze.json').read_text(encoding='utf-8'))
for row in manifest['files']:
    path = ROOT / row['path']
    assert path.stat().st_size == row['bytes']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256'], row['path']
spec = importlib.util.spec_from_file_location('k2_root_arithmetic', LAB / 'muon_clip.py')
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
torch.set_num_threads(1)
rng = np.random.default_rng(2901)
ns_checks = []
# SVD + scalar polynomial, rather than the implementation's repeated Gram products.
for shape in [(5, 3), (3, 5), (4, 4)]:
    raw = rng.normal(size=shape)
    u, s, vh = np.linalg.svd(raw, full_matrices=False)
    for steps in [0, 1, 2, 5, 10]:
        values = s / (np.linalg.norm(raw) + 1e-7)
        for _ in range(steps):
            values = np.array([3.4445*x - 4.775*x**3 + 2.0315*x**5 for x in values])
        expected = (u * values) @ vh
        actual = module.newton_schulz(torch.tensor(raw), steps=steps).numpy()
        error = float(np.max(np.abs(actual - expected)))
        assert error < 5e-12, (shape, steps, error)
        ns_checks.append({'shape': shape, 'steps': steps, 'max_abs_error': error})

# Scalar projections + complex rotations, independent of the batched einsum route.
w = module.toy_weights()
inputs = rng.normal(size=(4, 2))
angles = np.array([0., .17, -.9, 2.1])
expected = np.zeros((2, 4, 4))
for head in range(2):
    for query in range(4):
        for key in range(4):
            qc = sum(float(w.qc[head, 0, d]) * inputs[query, d] for d in range(2))
            kc = sum(float(w.kc[head, 0, d]) * inputs[key, d] for d in range(2))
            qz = complex(*[sum(float(w.qr[head, r, d])*inputs[query, d] for d in range(2)) for r in range(2)]) * cmath.exp(1j*angles[query])
            kz = complex(*[sum(float(w.kr_shared[r, d])*inputs[key, d] for d in range(2)) for r in range(2)]) * cmath.exp(1j*angles[key])
            expected[head, query, key] = (qc*kc + (qz*kz.conjugate()).real) / math.sqrt(3)
actual = module.toy_attention_scores(w, torch.tensor(inputs), torch.tensor(angles)).numpy()
score_error = float(np.abs(actual - expected).max())
assert score_error < 1e-12
maxima = np.array([max(expected[h, q, k] for q in range(4) for k in range(q+1)) for h in range(2)])
clipped, gamma = module.clip_weights(w, torch.tensor(maxima), threshold=17.)
clip_expected = expected * np.where(maxima > 17, 17/maxima, 1)[:, None, None]
clip_actual = module.toy_attention_scores(clipped, torch.tensor(inputs), torch.tensor(angles)).numpy()
clip_error = float(np.abs(clip_actual - clip_expected).max())
assert clip_error < 1e-12

# Three outcomes away from old policy: independent Python log-sum-exp finite differences.
old, rewards, tau = [.2, .3, .5], [-1., .7, 2.], .37
z = [.3, -.5, .9]
def independent_loss(values):
    maximum = max(values)
    logsum = maximum + math.log(sum(math.exp(v-maximum) for v in values))
    mean = sum(rewards)/len(rewards)
    return sum((r-mean-tau*(v-logsum-math.log(p)))**2 for r, v, p in zip(rewards, values, old))/len(values)
zt = torch.tensor(z, dtype=torch.float64, requires_grad=True)
loss = module.squared_policy_residual(zt, torch.tensor(old, dtype=torch.float64), torch.tensor(rewards, dtype=torch.float64), tau=tau)
gradient, = torch.autograd.grad(loss, zt)
finite = []
for i in range(3):
    plus, minus = z.copy(), z.copy()
    plus[i] += 1e-5
    minus[i] -= 1e-5
    finite.append((independent_loss(plus)-independent_loss(minus))/2e-5)
gradient_error = float(np.abs(gradient.numpy()-finite).max())
assert abs(loss.item()-independent_loss(z)) < 1e-14 and gradient_error < 1e-9

def command(args, cwd):
    return subprocess.run([sys.executable, '-X', 'utf8', *map(str, args)], cwd=cwd, capture_output=True, text=True, encoding='utf-8')
checks = command([LAB / 'check_examples.py'], ROOT)
assert checks.returncode == 0 and 'Ran 24 tests' in checks.stderr, checks.stderr
consistency = command([ROOT / 'research/reading/kimi-k2-topic-verify.py'], ROOT)
assert consistency.returncode == 0, consistency.stderr
with tempfile.TemporaryDirectory(prefix='llm-k2-root-') as temp:
    saved = Path(temp) / 'new-result'
    result = command([LAB / 'run_lab.py', '--out', saved], temp)
    assert result.returncode == 0, result.stderr
    actual_report = json.loads((saved / 'report.json').read_text(encoding='utf-8'))
    frozen_report = json.loads((LAB / 'validation/final/report.json').read_text(encoding='utf-8'))
    assert actual_report == frozen_report
    before = (saved / 'report.json').read_bytes()
    repeated = command([LAB / 'run_lab.py', '--out', saved], temp)
    assert repeated.returncode != 0 and 'FileExistsError' in repeated.stderr
    assert (saved / 'report.json').read_bytes() == before

record = {'date': '2026-09-20', 'frozen_files_checked': len(manifest['files']),
          'NS_SVD_scalar_oracles': ns_checks, 'complex_rotation_score_max_abs_error': score_error,
          'clipping_max_abs_error': clip_error, 'three_outcome_policy_gradient_error': gradient_error,
          'unittest_methods_passed': 24, 'unittest_output': checks.stdout + checks.stderr,
          'prior_consistency': json.loads(consistency.stdout), 'foreign_cwd_report_equal': True,
          'existing_output_refused_and_preserved': True,
          'scope': 'Small CPU arithmetic and saved-output behavior; no K2 weights, full training, GPU or performance claims.'}
(ROOT / 'research/kimi-k2-topic-root-independent-validation.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({key: value for key, value in record.items() if key not in ('unittest_output', 'prior_consistency', 'NS_SVD_scalar_oracles')}, ensure_ascii=False, indent=2))
