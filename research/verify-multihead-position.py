"""Root review: compare original Lab27 with PyTorch MHA and complex rotations.

CPU float64, hand-set/random numeric inputs, no training or downloaded weights.
"""
import cmath
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'labs/27-multihead-position/multihead_position.py'
spec = importlib.util.spec_from_file_location('lab27', SOURCE)
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
torch.set_num_threads(1)
torch.manual_seed(20260920)
DTYPE = torch.float64


def tensor(values):
    return torch.tensor(values, dtype=DTYPE)


def make_mha(matrices, heads):
    width = len(matrices[0])
    model = torch.nn.MultiheadAttention(width, heads, dropout=0, bias=False,
                                       batch_first=True, dtype=DTYPE)
    with torch.no_grad():
        # nn.Linear stores output-by-input matrices; Lab27 uses row vectors.
        model.in_proj_weight.copy_(torch.cat([tensor(w).T for w in matrices[:3]]))
        model.out_proj.weight.copy_(tensor(matrices[3]).T)
    model.eval()
    return model


def run_mha(model, x, causal):
    length = x.shape[0]
    mask = torch.ones(length, length, dtype=torch.bool).triu(1) if causal else None
    output, weights = model(x[None], x[None], x[None], attn_mask=mask,
                            need_weights=True, average_attn_weights=False)
    return output[0], weights[0]


results = []
for width, heads in [(4, 1), (4, 2), (6, 3)]:
    for length in [1, 3, 5]:
        x = torch.randn(length, width, dtype=DTYPE)
        matrices = [torch.randn(width, width, dtype=DTYPE).tolist() for _ in range(4)]
        model = make_mha(matrices, heads)
        for causal in [False, True]:
            with torch.no_grad():
                reference, weights = run_mha(model, x, causal)
            actual = lab.multi_head_fused(x.tolist(), *matrices, heads, causal=causal)
            error = (reference - tensor(actual['output'])).abs().max().item()
            weight_error = (weights - tensor([h['weights'] for h in actual['heads']])).abs().max().item()
            assert error < 1e-11 and weight_error < 1e-12
            results.append(dict(width=width, heads=heads, length=length, causal=causal,
                                output_max_error=error, weights_max_error=weight_error))

# Recompute the persisted authored report with a different implementation.
report = json.loads((ROOT / 'labs/27-multihead-position/validation/default/report.json').read_text('utf-8'))
model = make_mha([lab.I4, lab.I4, lab.I4, lab.WO], 2)
x = tensor(lab.X)
original, original_weights = run_mha(model, x, True)
torch.testing.assert_close(original, tensor(report['multihead']['result']['output']), rtol=0, atol=1e-12)
order = torch.tensor([1, 0, 2])
shuffled, _ = run_mha(model, x[order], True)
torch.testing.assert_close(original[-1], shuffled[-1], rtol=0, atol=1e-12)
all_rows_error = (shuffled - original[order]).abs().max().item()
assert abs(all_rows_error - report['permutation']['causal_all_rows_equivariance_difference']) < 1e-12
positions = tensor(lab.POSITION_TABLE)
positioned, _ = run_mha(model, x + positions, True)
moved_content, _ = run_mha(model, x[order] + positions, True)
torch.testing.assert_close(positioned[-1], tensor(report['permutation']['learned_form_original_last']), rtol=0, atol=1e-12)
torch.testing.assert_close(moved_content[-1], tensor(report['permutation']['learned_form_fixed_slots_permuted_last']), rtol=0, atol=1e-12)
derivatives = {}
for causal in [False, True]:
    inputs = x.clone().requires_grad_(True)
    output, _ = run_mha(model, inputs + positions, causal)
    derivative, = torch.autograd.grad(output[0].sum(), inputs)
    future_magnitude = derivative[1:].abs().max().item()
    assert future_magnitude == 0 if causal else future_magnitude > 0.1
    derivatives[str(causal)] = future_magnitude

rotation_checks = []
for width in [2, 4, 8]:
    for start, shift in [(0, 1), (1, 7), (30, -7)]:
        actual = lab.sinusoidal([start], width)[0]
        shifted = lab.shift_sinusoidal(actual, shift)
        expected = []
        for pair in range(width // 2):
            angular_rate = math.exp(-2 * pair / width * math.log(10000))
            rotated = cmath.exp(1j * start * angular_rate) * cmath.exp(1j * shift * angular_rate)
            expected.extend([rotated.imag, rotated.real])
        error = max(abs(a - b) for a, b in zip(shifted, expected))
        assert error < 1e-12
        rotation_checks.append(dict(width=width, start=start, shift=shift, max_error=error))

distance = torch.arange(3, dtype=DTYPE)
bias = -(distance[:, None] - distance[None, :]).abs() * math.log(2)
bias.masked_fill_(torch.ones(3, 3, dtype=torch.bool).triu(1), -torch.inf)
weights = bias.softmax(-1)
values = tensor([[10], [20], [30]])
relative_output = (weights @ values)[-1].item()
assert abs(relative_output - 170 / 7) < 1e-12
assert abs(relative_output - report['positions']['relative_bias_last_output'][0]) < 1e-12

summary = dict(checked_at='2026-09-20', script_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
               torch_version=torch.__version__, device='cpu', dtype='float64', seed=20260920,
               mha_cases=results, authored_report_comparison='passed',
               causal_all_rows_equivariance_counterexample=all_rows_error,
               future_derivative_magnitude=derivatives, complex_rotation_cases=rotation_checks,
               relative_bias_output=relative_output,
               scope='Independent arithmetic and autograd; no training, GPU, pretrained model or task evaluation.')
target = ROOT / 'research/reading/multihead-position-root-validation.json'
target.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'mha_cases': len(results), 'rotation_cases': len(rotation_checks),
                  'max_mha_output_error': max(r['output_max_error'] for r in results),
                  'future_derivative_magnitude': derivatives,
                  'report': str(target)}, ensure_ascii=False))
