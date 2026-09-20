"""Run deterministic, original small-tensor K3 arithmetic on CPU."""
import argparse
import hashlib
import json
import platform
from pathlib import Path

import torch

from k3_arithmetic import (MLAInputs, block_trace, cache_ledger, compressed_mla,
                           decay_logits, delta_state, depth_attention, expanded_mla,
                           merge_summaries, prefix, situ, softmax_summary)


def t(data):
    return torch.tensor(data, dtype=torch.float64)


def example():
    return MLAInputs(
        t([[1, .5], [-.5, 1], [.25, -1]]), t([[.2], [-.3], [.4]]),
        t([[[1, 0], [.5, -.25], [-.5, 1]], [[.2, .8], [-.3, .6], [1, -.2]]]),
        t([[[.4], [.1], [-.2]], [[-.3], [.5], [.6]]]),
        t([[[1, .2], [-.3, .5]], [[.4, -.2], [.1, 1]]]),
        t([[[1, .1], [.2, .8]], [[.5, -.2], [.3, 1.2]]]),
        t([[[0, .3], [-.2, .1], [.5, -.3]], [[.2, -.4], [0, .2], [-.1, .6]]]),
    )


def run():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    x = example()
    expanded, compressed = expanded_mla(x), compressed_mla(x)
    decode = torch.stack([compressed_mla(prefix(x, length))[2][:, -1] for length in range(1, 4)], dim=1)
    sources = t([[[2, 0], [0, 2]], [[0, 2], [2, 0]], [[1, 1], [-1, 1]]])
    query, gain = t([1, -.25]), t([1, 1])
    mixed, weights, scores = depth_attention(sources, query, gain)
    zero_mixed, zero_weights, _ = depth_attention(sources, torch.zeros_like(query), gain)
    left, right = softmax_summary(scores[:2], sources[:2]), softmax_summary(scores[2:], sources[2:])
    _, ell, total = merge_summaries(left, right)
    online = total / ell[:, None]
    contributions = t([[[1, 0]], [[0, 2]], [[-1, 1]], [[2, -1]]])
    final, block_sources, trace, final_weights = block_trace(t([[2, 0]]), contributions, t([0, 0]), 1)
    z = t([-8, -2, 0, 2, 8])
    old, bounded = decay_logits(z)
    keys, values = t([[1, 0], [0, 1]]), t([[2], [1]])
    alpha, beta = t([[.8, .5], [.8, .5]]), t([.5, .5])
    ordered = delta_state(keys, values, alpha, beta)
    reversed_order = delta_state(keys.flip(0), values.flip(0), alpha, beta)
    activations = situ(t([0, 1, 10, 100]), t([0, 1, 10, 100]))
    return {
        'scope': 'Original CPU arithmetic; not K3 inference/training, full MLA/FLA kernel or model benchmark.',
        'runtime': {'python': platform.python_version(), 'torch': torch.__version__, 'device': 'cpu', 'dtype': 'float64', 'threads': 1},
        'MLA': {'inputs': {name: value.tolist() for name, value in vars(x).items()},
                'dimensions': {'H': 2, 'T': 3, 'R': 2, 'Dc': 2, 'Ds': 1, 'Dv': 2},
                'max_score_difference': float((expanded[0] - compressed[0]).abs().max()),
                'max_probability_difference': float((expanded[1] - compressed[1]).abs().max()),
                'max_gated_output_difference': float((expanded[2] - compressed[2]).abs().max()),
                'max_prefix_decode_difference': float((decode - compressed[2]).abs().max()),
                'causal_probabilities': expanded[1].tolist(), 'gated_output': expanded[2].tolist(),
                'tiny_cache_elements': {'expanded': 3 * 2 * (2 + 1 + 2), 'compressed': 3 * (2 + 1)},
                'scope': 'Latent already normalized; no Q-low-rank/input projection, full model output projection, production cache allocator or quantization.'},
        'AttnRes': {'sources_S_T_D': sources.tolist(), 'query_D': query.tolist(), 'gain_D': gain.tolist(),
                    'weights_S_T': weights.tolist(), 'mixed_T_D': mixed.tolist(),
                    'zero_query_weights': zero_weights.tolist(), 'zero_query_average': zero_mixed.tolist(),
                    'ordinary_residual_sum': sources.sum(dim=0).tolist(),
                    'online_merge_max_error': float((online - mixed).abs().max()),
                    'block_trace': trace, 'block_final_sources': block_sources.tolist(), 'block_final': final.tolist(),
                    'block_final_weights': final_weights.tolist(),
                    'scope': 'Depth source mixing at each fixed token. Block trace uses explicit constant synthetic sublayer outputs, not a trained decoder.'},
        'bounded_decay': {'A': 0, 'z': z.tolist(), 'Linear_log_decay': old.tolist(), 'K3_log_decay': bounded.tolist(),
                          'Linear_alpha': old.exp().tolist(), 'K3_alpha': bounded.exp().tolist(),
                          'log_inverse_16_token_at_z8': {'Linear': float(-16 * old[-1]), 'K3': float(-16 * bounded[-1])},
                          'log_BF16_max': torch.tensor(torch.finfo(torch.bfloat16).max, dtype=torch.float64).log().item(),
                          'scope': 'Conditional range arithmetic only, not execution of FLA or proof of all-intermediate safety.'},
        'KDA_order': {'keys': keys.tolist(), 'values': values.tolist(), 'alpha': alpha.tolist(), 'beta': beta.tolist(),
                      'state_original': ordered.tolist(), 'state_reversed': reversed_order.tolist(),
                      'max_difference': float((ordered - reversed_order).abs().max())},
        'SiTU': {'gate_equals_up': [0, 1, 10, 100], 'activation': activations.tolist(),
                 'coordinate_bound': 100, 'last_coordinate_after_weight_500': float(activations[-1] * 500)},
        'cache': {'payload_only': cache_ledger(), 'excluded': ['model weights', 'temporary buffers', 'allocator/padding', 'AttnRes activation history', 'KDA convolution state', 'multiple KDA prefix snapshots', 'quantization metadata'],
                  'scope': 'MLA BF16 conditional tensor payload; KDA single recurrent state separately assumes float32, not a production allocation measurement.'},
        'code_sha256': {name: hashlib.sha256((Path(__file__).parent / name).read_bytes()).hexdigest() for name in ['k3_arithmetic.py', 'run_lab.py', 'check_examples.py']},
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='Create a new directory; existing directories are refused.')
    args = parser.parse_args()
    content = json.dumps(run(), ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if args.out is None:
        print(content, end='')
    else:
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out / 'report.json').write_text(content, encoding='utf-8')
        print(f'Wrote {args.out / "report.json"}')
