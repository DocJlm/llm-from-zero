"""New-shape/seed independent review. Does not mutate Lab52 or its frozen run."""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import math
import random
import sys
import torch

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/52-diffusion-language'
sys.path.insert(0, str(LAB))
import mechanisms as m
import oracle as o

torch.set_num_threads(1)
rng = random.Random(52917)
shapes = {'E': [8, 4], 'P': [8, 4], 'Wq': [4, 3], 'Wk': [4, 3],
          'Wv': [4, 2], 'Wo': [2, 4], 'Wlm': [4, 5], 'b': [5]}
spec = {name: {'shape': shape, 'values_row_major': [rng.uniform(-.8, .8) for _ in range(math.prod(shape))]}
        for name, shape in shapes.items()}
clean = [[6, 0, 4, 6, 1, 4, 7], [6, 2, 0, 3, 1, 4, 7], [7] * 7]
docs = [[1, 1, 1, 2, 2, 2, -1], [3] * 6 + [-1], [-1] * 7]
valid = [[x != -1 for x in row] for row in docs]
positions = [[0, 1, 2, 0, 1, 2, 0], [0, 1, 2, 3, 4, 5, 0], [0] * 7]
eligible = [[False, False, True, False, True, True, False],
            [False, False, True, True, True, True, False], [False] * 7]
selected = [[False, False, True, False, True, False, False],
            [False, False, False, True, False, True, False], [False] * 7]
times = {'1': .2, '2': .65, '3': .9}
delta_values = [[[rng.uniform(-.04, .04) for _ in range(4)] for _ in range(7)] for _ in range(3)]
noisy = [[5 if selected[r][i] else v for i, v in enumerate(row)] for r, row in enumerate(clean)]

def scalar_loss(parameters, delta, mode, visibility, reduction):
    raw = o.forward(noisy, docs, valid, positions, parameters, delta, visibility)
    numerators, counts, total_mask = {}, {}, 0
    for r, row in enumerate(clean):
        for i, label in enumerate(row):
            if not eligible[r][i]:
                continue
            key = (r, docs[r][i])
            counts[key] = counts.get(key, 0) + 1
            numerators.setdefault(key, 0.0)
            if not selected[r][i]:
                continue
            source = i if mode == 'same_position' else i - 1
            assert source >= 0 and docs[r][source] == docs[r][i]
            values = raw[r][source]
            peak = max(values)
            ce = peak + math.log(sum(math.exp(x - peak) for x in values)) - values[label]
            weight = 1 / times[str(docs[r][i])]
            if reduction == 'cart':
                weight = sum(.05 * .9 ** (abs(positions[r][i] - positions[r][j]) - 1)
                    for j in range(7) if valid[r][j] and docs[r][j] == docs[r][i]
                    and noisy[r][j] != 5 and j != i)
            numerators[key] += ce * weight
            total_mask += 1
    if reduction == 'response_mean':
        return sum(numerators[k] / counts[k] for k in counts) / len(counts)
    return sum(numerators.values()) / (total_mask if reduction == 'random_mask' else sum(counts.values()))

directions = {name: [rng.uniform(-1, 1) for _ in item['values_row_major']] for name, item in spec.items()}
directions['delta'] = [rng.uniform(-1, 1) for _ in range(84)]
records = []
for mode in ('same_position', 'previous_in_document'):
    for visibility in ('bidirectional', 'causal_control'):
        for reduction in m.LOSS_NAMES:
            parameters = m.parameters({'parameters': spec})
            delta = torch.tensor(delta_values, dtype=m.DTYPE, requires_grad=True)
            raw = m.predict(noisy, docs, valid, positions, parameters, delta, visibility)
            reference = torch.tensor(o.forward(noisy, docs, valid, positions, spec, delta_values, visibility), dtype=m.DTYPE)
            forward_error = float((raw.detach() - reference).abs().max())
            assert forward_error < 2e-13
            logits, sources = m.align(raw, docs, valid, mode)
            cart = m.cart_weights(noisy, docs, valid, positions, selected)
            value, info = m.loss(logits, clean, eligible, selected, docs, valid, sources, times, reduction, cart)
            loss_error = abs(float(value.detach()) - scalar_loss(spec, delta_values, mode, visibility, reduction))
            assert loss_error < 2e-13 and (info['targets'], info['masks'], info['responses']) == (7, 4, 3)
            gradients = torch.autograd.grad(value, [*parameters.values(), delta])
            assert torch.count_nonzero(gradients[-1][2]) == 0
            errors = {}
            for name, gradient in zip([*spec, 'delta'], gradients):
                direction = directions[name]
                analytic = sum(a * b for a, b in zip(gradient.reshape(-1).tolist(), direction))
                values = []
                for sign in (1, -1):
                    altered, changed_delta = deepcopy(spec), deepcopy(delta_values)
                    if name == 'delta':
                        for index, offset in enumerate(direction):
                            r, rest = divmod(index, 28)
                            i, k = divmod(rest, 4)
                            changed_delta[r][i][k] += sign * 1e-6 * offset
                    else:
                        altered[name]['values_row_major'] = [x + sign * 1e-6 * offset
                            for x, offset in zip(altered[name]['values_row_major'], direction)]
                    values.append(scalar_loss(altered, changed_delta, mode, visibility, reduction))
                error = abs(analytic - (values[0] - values[1]) / 2e-6)
                assert error < 2e-8, (mode, visibility, reduction, name, error)
                errors[name] = error
            records.append({'mode': mode, 'visibility': visibility, 'reduction': reduction,
                'forward_error': forward_error, 'loss_error': loss_error, 'directional_errors': errors})

decoding = {'initial_ids': [[6, 5, 5, 4, 7, 7, 7], [6, 5, 5, 5, 5, 5, 4], [7] * 7],
    'doc_ids': [[4] * 4 + [-1] * 3, [5] * 7, [-1] * 7],
    'valid': [[True] * 4 + [False] * 3, [True] * 7, [False] * 7],
    'position_ids': [[0, 1, 2, 3, 0, 0, 0], list(range(7)), [0] * 7],
    'mutable': [[False, True, True, False, False, False, False], [False] + [True] * 5 + [False], [False] * 7],
    'steps': 6, 'dream_eps': .003, 'temperature': .7,
    'uniform_tapes': {name: [[[rng.random() for _ in range(7)] for _ in range(3)] for _ in range(6)]
                      for name in ('candidate_tokens', 'position_priority', 'bernoulli_reveal')}}
fixture = {'parameters': spec, 'shape': {'d': 4}, 'decoding': decoding}
decode_records = []
def compare(a, b):
    if isinstance(b, dict):
        assert set(a) == set(b)
        return max((compare(a[k], b[k]) for k in b), default=0)
    if isinstance(b, list):
        assert len(a) == len(b)
        return max((compare(x, y) for x, y in zip(a, b)), default=0)
    if isinstance(b, float):
        assert abs(a - b) < 2e-13
        return abs(a - b)
    assert a == b
    return 0
for mode in ('same_position', 'previous_in_document'):
    for schedule in ('quotient_remainder', 'dream_floor', 'bernoulli'):
        for policy in ('confidence', 'random_priority'):
            actual = m.decode(fixture, m.parameters(fixture, False), mode, policy, schedule)
            error = compare(actual, o.replay_decode(fixture, mode, policy, schedule, False))
            for r, row in enumerate(actual['final_ids']):
                for i, token in enumerate(row):
                    assert token != 5
                    if not decoding['mutable'][r][i]:
                        assert token == decoding['initial_ids'][r][i]
            decode_records.append({'mode': mode, 'schedule': schedule, 'policy': policy, 'max_error': error,
                'budgets': [x['budgets'] for x in actual['steps']], 'final_ids': actual['final_ids']})

result = {'scope': 'new fixture independent scalar-forward and per-block directional differences; no training',
    'seed': 52917, 'shape': {'B': 3, 'T': 7, 'd': 4, 'dk': 3, 'dv': 2},
    'source_sha256': {name: hashlib.sha256((LAB / name).read_bytes()).hexdigest() for name in ('mechanisms.py', 'oracle.py')},
    'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'directional_cases': len(records) * 9, 'maximum_directional_error': max(max(r['directional_errors'].values()) for r in records),
    'training': records, 'decode_paths': decode_records,
    'limits': 'Uses author independent stdlib forward, but new scalar reduction and new seed/layout/widths/tapes. No full coordinate repeat.'}
output = ROOT / 'research/reading/diffusion-language-root-check.json'
with output.open('x', encoding='utf-8') as stream:
    stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: result[k] for k in ('scope', 'shape', 'directional_cases', 'maximum_directional_error')}, ensure_ascii=False))
