"""Root review: frozen bytes, independent simultaneous state solve, actual CLI replay."""
from pathlib import Path
import hashlib
import importlib.util
import json
import subprocess
import sys
import torch

ROOT = Path(__file__).resolve().parents[1]
frozen = ROOT / 'research/reading/kimi-linear-topic-freeze.json'
assert hashlib.sha256(frozen.read_bytes()).hexdigest() == '506b9e2444c2fc0ba920fb76d850dc794d006a9ecdabb23b12d6ef196dc33f1d'
manifest = json.loads(frozen.read_text(encoding='utf-8'))
for row in manifest['files']:
    raw = (ROOT / row['path']).read_bytes()
    assert len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256'], row['path']
spec = importlib.util.spec_from_file_location('root_kda_memory', ROOT / 'labs/31-kimi-linear/kda_memory.py')
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
torch.set_num_threads(1)
gen = torch.Generator().manual_seed(9031)
rows = []
for dk, dv in [(1, 1), (2, 3), (4, 1), (4, 3)]:
    for length in [1, 7, 11]:
        q = torch.randn(length, dk, generator=gen, dtype=torch.float64)
        k = torch.randn(length, dk, generator=gen, dtype=torch.float64)
        k /= torch.linalg.vector_norm(k, dim=-1, keepdim=True)
        v = torch.randn(length, dv, generator=gen, dtype=torch.float64)
        alpha = .5 + .49 * torch.rand(length, dk, generator=gen, dtype=torch.float64)
        beta = torch.rand(length, generator=gen, dtype=torch.float64)
        initial = torch.randn(dk, dv, generator=gen, dtype=torch.float64)
        # Assemble all states simultaneously: S_t - A_t S_(t-1) = beta_t k_t v_t^T.
        # Row-major vec(A S) = (A kron I_dv) vec(S); no scalar recurrence or UT formula.
        width = dk * dv
        system = torch.eye(length * width, dtype=torch.float64)
        rhs = torch.empty(length * width, dtype=torch.float64)
        for t in range(length):
            transition = (torch.eye(dk, dtype=torch.float64) - beta[t] * torch.outer(k[t], k[t])) @ torch.diag(alpha[t])
            block = torch.kron(transition.contiguous(), torch.eye(dv, dtype=torch.float64))
            sl = slice(t * width, (t + 1) * width)
            rhs[sl] = (beta[t] * torch.outer(k[t], v[t])).flatten()
            if t:
                system[sl, (t - 1) * width:t * width] = -block
            else:
                rhs[sl] += block @ initial.flatten()
        all_states = torch.linalg.solve(system, rhs).reshape(length, dk, dv)
        output = torch.einsum('tk,tkv->tv', q, all_states)
        errors = []
        for actual, final in [lab.recurrent(q, k, v, alpha, beta, initial),
                              lab.chunked(q, k, v, alpha, beta, initial, 4),
                              lab.chunked(q, k, v, alpha, beta, initial, 20)]:
            error = max((actual - output).abs().max().item(), (final - all_states[-1]).abs().max().item())
            assert error < 2e-12, error
            errors.append(error)
        rows.append({'T': length, 'dk': dk, 'dv': dv, 'maximum_errors': errors})

actual = json.loads(subprocess.check_output([sys.executable, '-X', 'utf8', str(ROOT / 'labs/31-kimi-linear/run_lab.py')],
                                           cwd=ROOT.parent, text=True, encoding='utf-8'))
saved = json.loads((ROOT / 'labs/31-kimi-linear/validation/default/report.json').read_text(encoding='utf-8'))
assert actual == saved
refusal = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'labs/31-kimi-linear/run_lab.py'), '--out',
                          str(ROOT / 'labs/31-kimi-linear/validation/default')],
                         cwd=ROOT.parent, capture_output=True, text=True, encoding='utf-8')
assert refusal.returncode and 'FileExistsError' in refusal.stderr
assert json.loads((ROOT / 'labs/31-kimi-linear/validation/default/report.json').read_text()) == saved
result = {'status': 'passed', 'frozen_files_verified': len(manifest['files']),
          'independent_simultaneous_state_systems': rows, 'foreign_cwd_cli_matches_saved_report': True,
          'existing_output_refused_and_unchanged': True,
          'scope': '12 independent dense Kronecker state systems; actual CPU only. No original FLA or full trained Kimi model.'}
(ROOT / 'research/kimi-linear-topic-root-verification.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(f'{len(manifest["files"])} frozen files verified; 12 independent state systems and CLI replay/refusal passed.')
