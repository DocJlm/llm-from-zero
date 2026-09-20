"""Run explicit CPU matrix arithmetic for Muon/QK-Clip and a fixed RL pair."""

import argparse
import hashlib
import json
import platform
from pathlib import Path

import torch

from muon_clip import (MLAWeights, adam_first_direction, causal_head_max, clip_weights,
                       k2_shape_scale, momentum_direction, newton_schulz,
                       partial_polar, rms, squared_policy_residual, storage_ledger,
                       toy_attention_scores, toy_weights)


def run():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    t = lambda data: torch.tensor(data, dtype=torch.float64)
    tall = t([[4, 0], [0, .2], [0, 0], [0, 0]])
    exact = partial_polar(tall)
    precision_input = t([[4, 1], [.1, 2], [.2, -.4]])
    baseline = newton_schulz(precision_input)
    iteration_rows = []
    for steps in [0, 1, 2, 5, 10]:
        direction = newton_schulz(tall, steps=steps)
        iteration_rows.append({'steps': steps, 'singular_values': torch.linalg.svdvals(direction).tolist(),
                               'scaled_RMS': float(rms(k2_shape_scale(direction))),
                               'distance_to_exact_polar': float(torch.linalg.vector_norm(direction - exact))})
    precision_rows = []
    for label, dtype in [('float64', torch.float64), ('float32', torch.float32), ('bfloat16', torch.bfloat16)]:
        actual = newton_schulz(precision_input, dtype=dtype)
        precision_rows.append({'actual_CPU_dtype': label, 'singular_values': torch.linalg.svdvals(actual.double()).tolist(),
                               'max_abs_difference_to_float64_NS': float((actual.double() - baseline).abs().max()),
                               'scaled_RMS': float(rms(k2_shape_scale(actual.double())))})

    # One actual parameter update in a tiny, explicit regression problem.
    x, y, w = t([[1, 0], [0, 2], [1, 1]]), t([[1, 0], [0, -2], [1, -1]]), t([[.4, -.2], [.1, .3]])
    w.requires_grad_()
    before = .5 * (x @ w.T - y).square().mean()
    gradient, = torch.autograd.grad(before, w)
    direction, moment = momentum_direction(gradient, torch.zeros_like(gradient))
    lr, decay = .1, .01
    updated = (1 - lr * decay) * w.detach() - lr * direction
    after = .5 * (x @ updated.T - y).square().mean()
    compare = t([[4, 1], [.1, 2]])
    adam, polar = adam_first_direction(compare), partial_polar(compare)
    equal_adam, equal_muon = .2 * adam / rms(adam), .2 * polar / rms(polar)

    weights, inputs, angles = toy_weights(), t([[1, 0], [0, 1]]), t([0, .5])
    original_scores = toy_attention_scores(weights, inputs, angles)
    old_max = causal_head_max(original_scores)
    clipped, gamma = clip_weights(weights, old_max)
    clipped_scores = toy_attention_scores(clipped, inputs, angles)
    changed_weights = MLAWeights(weights.qc * 1.1, weights.kc * 1.1, weights.qr * 1.21, weights.kr_shared)
    stale_clipped, _ = clip_weights(changed_weights, old_max)
    wrong = MLAWeights(clipped.qc, clipped.kc, clipped.qr, clipped.kr_shared * gamma[0])

    old, rewards = t([.4, .6]), t([1, 0])
    logits = old.log().requires_grad_()
    policy_before = squared_policy_residual(logits, old, rewards)
    policy_gradient, = torch.autograd.grad(policy_before, logits)
    new_logits = logits.detach() - .1 * policy_gradient

    return {
        'scope': 'Original CPU small matrices; no K2/full-model training, upstream execution or GPU benchmark.',
        'runtime': {'python': platform.python_version(), 'torch': torch.__version__, 'device': 'cpu', 'threads': 1, 'main_dtype': 'float64', 'additional_actual_CPU_dtypes': ['float32', 'bfloat16']},
        'polar_and_NS': {'tall_input': tall.tolist(), 'ideal_polar': exact.tolist(), 'full_rank_polar_RMS': float(rms(exact)),
                         'ideal_scaled_RMS': float(rms(k2_shape_scale(exact))),
                         'rank_one_scaled_RMS': float(rms(k2_shape_scale(partial_polar(t([[1, 0], [0, 0]]))))),
                         'NS_eps': 1e-7, 'iterations': iteration_rows, 'precision_input': precision_input.tolist(), 'precision_observations': precision_rows},
        'direction_comparison': {'gradient': compare.tolist(), 'Adam_first': adam.tolist(), 'exact_polar': polar.tolist(),
                                 'equal_RMS_distance': float(torch.linalg.vector_norm(equal_adam - equal_muon)),
                                 'equal_RMS_condition': 'Only this direction-comparison display explicitly normalizes both RMS to .2; not an added K2 training rule.'},
        'one_matrix_regression_update': {'x': x.tolist(), 'y': y.tolist(), 'weight_before': w.detach().tolist(), 'loss_definition': '.5*mean((X@W.T-Y)^2)', 'loss_before': float(before.detach()), 'gradient': gradient.tolist(), 'initial_momentum': 'zeros', 'momentum_after': moment.tolist(), 'momentum_convention': 'M=mu*M_previous+G (K2 Algorithm 1 simplification)', 'lr': lr, 'weight_decay': decay, 'NS_scaled_direction': direction.tolist(), 'weight_after': updated.tolist(), 'loss_after': float(after), 'scope': 'One actual update only; not a language model or optimizer quality comparison.'},
        'QKClip': {'weights': {name: getattr(weights, name).tolist() for name in ['qc', 'kc', 'qr', 'kr_shared']}, 'inputs': inputs.tolist(), 'angles_radians': angles.tolist(), 'score_dimension': 3, 'old_scores_unmasked': original_scores.tolist(), 'old_causal_head_max': old_max.tolist(), 'threshold': 100, 'gamma': gamma.tolist(), 'same_input_after_clip_causal_max': causal_head_max(clipped_scores).tolist(), 'same_input_proportionality_error': float((clipped_scores - gamma[:, None, None] * original_scores).abs().max()), 'double_input_causal_max': causal_head_max(toy_attention_scores(clipped, 2 * inputs, angles)).tolist(), 'changed_weights_old_statistic_causal_max': causal_head_max(toy_attention_scores(stale_clipped, inputs, angles)).tolist(), 'wrong_shared_key_other_head_max_difference': float((toy_attention_scores(wrong, inputs, angles)[1] - original_scores[1]).abs().max()), 'scope': 'Small projections and 2D rotations; shared toy latent/hidden input, no value/output/cache or full MLA model.'},
        'fixed_policy_pair': {'old_probability': old.tolist(), 'reward': rewards.tolist(), 'tau': .2, 'learning_rate': .1, 'loss_before': float(policy_before.detach()), 'gradient': policy_gradient.tolist(), 'new_probability': new_logits.softmax(dim=0).tolist(), 'loss_after': float(squared_policy_residual(new_logits, old, rewards)), 'scope': 'Fixed outcomes and rewards; one plain gradient-descent update, not complete sequence RL or K2 Muon parameter groups.'},
        'storage': {'conditions': '1.043T parameters; BF16 weights+FP32 gradients only; ideal division by 256 model-parallel devices.', **storage_ledger(), 'excluded': ['optimizer state', 'activations', 'buffers', 'padding', 'replication', 'sharding imbalance', 'KV cache']},
        'code_sha256': {name: hashlib.sha256((Path(__file__).parent / name).read_bytes()).hexdigest() for name in ['muon_clip.py', 'run_lab.py', 'check_examples.py']},
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='New output directory; an existing directory is refused.')
    args = parser.parse_args()
    result = run()
    content = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if args.out is None:
        print(content, end='')
    else:
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out / 'report.json').write_text(content, encoding='utf-8')
        print(f'Wrote {args.out / "report.json"}')
