"""Run original tiny arrays; save only into a new directory."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
import torch
from gemma_arithmetic import (allowed_mask, branch_residual, distillation, geglu,
                              gqa, kv_budget, restricted_teacher, rms_norm,
                              softcap, spatial_pool)


def inputs():
    q = (torch.arange(64, dtype=torch.float64).reshape(4, 4, 4) % 13 - 6) / 5
    k = (torch.arange(32, dtype=torch.float64).reshape(2, 4, 4) % 9 - 4) / 4
    v = torch.arange(32, dtype=torch.float64).reshape(2, 4, 4) / 10
    return q, k, v


def report():
    torch.set_num_threads(1)
    q, k, v = inputs()
    out, p, raw = gqa(q, k, v, window=2)
    out3, p3, _ = gqa(q, k, v, window=2, cap=None, qk_norm=True, factor=2)
    zero_scores = torch.zeros(4, 4, dtype=torch.float64)
    bad = softcap(zero_scores.masked_fill(~allowed_mask(4), -torch.inf), 2).softmax(-1)
    good = softcap(zero_scores, 2).masked_fill(~allowed_mask(4), -torch.inf).softmax(-1)
    x = torch.tensor([[3., 4.]], dtype=torch.float64)
    right, branch = branch_residual(x, torch.eye(2, dtype=torch.float64))
    wrong = rms_norm(x + branch)
    wg = torch.tensor([[.1, .2, -.3], [.4, -.2, .5]], dtype=torch.float64)
    wu = torch.tensor([[.3, -.1, .2], [.2, .4, -.2]], dtype=torch.float64)
    wd = torch.tensor([[.2, -.3], [.1, .4], [-.2, .5]], dtype=torch.float64)
    teacher = torch.tensor([.55, .25, .15, .05], dtype=torch.float64)
    z = torch.tensor([0., .2, -.1, .3], dtype=torch.float64, requires_grad=True)
    ce, kl, entropy = distillation(z, teacher)
    gradient, = torch.autograd.grad(ce, z)
    new_z = z.detach() - .4 * gradient
    after = distillation(new_z, teacher)[0]
    values = torch.arange(64, dtype=torch.float64).reshape(8, 8)
    features = torch.stack((values, values + 100), -1)
    here = Path(__file__).resolve().parent
    return {
        'scope': 'Original CPU float64 arrays; arithmetic, one student-logit update, conditional storage counts. No model weights, trained language ability, GPU or speed benchmark.',
        'runtime': {'python': platform.python_version(), 'torch': torch.__version__, 'device': 'cpu', 'dtype': 'float64'},
        'code_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (here / 'gemma_arithmetic.py', here / 'run_lab.py')},
        'attention': {'q': q.tolist(), 'k': k.tolist(), 'v': v.tolist(), 'window': 2, 'toy_cap': 2,
                      'g2_like_output': out.tolist(), 'g2_like_probabilities': p.tolist(), 'raw_scores': raw.tolist(),
                      'g3_like_output': out3.tolist(), 'g3_like_probabilities': p3.tolist(),
                      'g3_like_conditions': 'QK RMSNorm, no softcap, toy base100/factor2; not actual Gemma3 dimensions.'},
        'mask_order': {'good_first_row': good[0].tolist(), 'wrong_first_row': bad[0].tolist(), 'wrong_future_mass': float(bad[0, 1:].sum())},
        'branch_norm': {'input': x.tolist(), 'branch_postnorm_before_add': right.tolist(), 'wrong_norm_after_add': wrong.tolist()},
        'geglu': {'gate_weight': wg.tolist(), 'up_weight': wu.tolist(), 'down_weight': wd.tolist(), 'output': geglu(x, wg, wu, wd).tolist(), 'parameters': 18},
        'distillation': {'teacher': teacher.tolist(), 'student_logits': z.detach().tolist(), 'student_probability': z.detach().softmax(0).tolist(),
                         'CE': float(ce.detach()), 'teacher_entropy': float(entropy), 'forward_KL': float(kl.detach()),
                         'gradient': gradient.tolist(), 'step_size': .4, 'updated_logits': new_z.tolist(), 'updated_CE': float(after),
                         'hard_label_0_gradient': (z.detach().softmax(0) - torch.tensor([1., 0, 0, 0], dtype=torch.float64)).tolist(),
                         'explicit_subset_indices': [0, 2], 'explicit_subset_target': restricted_teacher(teacher, [0, 2]).tolist(),
                         'subset_scope': 'Deliberately chosen subset; not a claim about Gemma3 candidate sampling or replacement.'},
        'vision': {'input_shape': list(features.shape), 'pooled': spatial_pool(features).tolist(),
                   'wrong_flat_groups_first_channel': values.flatten().reshape(4, 16).mean(-1).tolist(),
                   'views_with_four_crops': 5, 'visual_vectors_for_five_views': 1280, 'scope': 'Already encoded features; no images or ViT inference.'},
        'cache': [kv_budget(8192), kv_budget(131072)],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='New directory only; omit to print JSON.')
    args = parser.parse_args()
    if args.out is not None and args.out.exists():
        parser.error('Output directory already exists; choose a new directory. Nothing overwritten.')
    result = report()
    text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if args.out is None:
        print(text, end='')
    else:
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out / 'results.json').write_text(text, encoding='utf-8')
        print(f'Saved {args.out / "results.json"}')


if __name__ == '__main__':
    main()
