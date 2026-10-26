"""Finite arithmetic and counterexamples. No model, training or upstream code runs."""
from pathlib import Path
from collections import Counter
from decimal import Decimal as Dec
from fractions import Fraction as F
from itertools import product
import hashlib
import json
import sys

D = Path(__file__).resolve().parent
R = D.parents[1]
data = json.loads((D / 'check-inputs.json').read_bytes(), parse_float=Dec)
pdf = R / '.references/seed-vision-primary-v1/papers/seedvl-v1.pdf'
assert hashlib.sha256(pdf.read_bytes()).hexdigest() == data['source_sha256']
out = {}

# Source figure dimensions, with explicitly selected nearest-multiple rounding.
def nearest28(n):
    assert n >= 28
    q, r = divmod(n, 28)
    assert r != 14, 'Tie rule is unpublished; do not invent one.'
    return (q + (r > 14)) * 28

grids = []
for w, h in [(1224, 400), (6000, 4000)]:
    rw, rh = nearest28(w), nearest28(h)
    patches = (rw // 14) * (rh // 14)
    pooled = (rw // 28) * (rh // 28)
    assert patches == 4 * pooled
    grids.append({'input_wh': [w, h], 'illustrative_resized_wh': [rw, rh],
                  'patches': patches, 'pooled_tokens': pooled})
assert [x['pooled_tokens'] for x in grids] == [616, 30602]
out['native_grid_arithmetic'] = {'rows': grids, 'heads_times_dim': 20 * 64,
    'scope': 'Arithmetic from paper description; no production preprocessor execution or image resizing.'}

# Every binary 2x2 arrangement; pooling collapses distinct arrangements.
cells = list(product((0, 1), repeat=4))
means = Counter(sum(c) / 4 for c in cells)
assert len(cells) == 16 and len(means) == 5 and means[0.5] == 6
out['pooling_information_loss'] = {'arrangements': 16, 'distinct_means': 5,
    'preimages_of_mean_half': 6, 'collision': [[1, 0, 0, 1], [0, 1, 1, 0]]}

# Feasibility inequalities only. This is NOT the unpublished allocation algorithm.
levels = [640, 512, 384, 256, 160, 128]
budget = 81920
capacities = {str(t): budget // t for t in levels}
assert capacities['640'] == 128 and capacities['128'] == 640
cases = 0
for per_frame in levels:
    for overhead in [0, 1, 4, 8]:
        cap = budget // (per_frame + overhead)
        assert cap * (per_frame + overhead) <= budget
        assert (cap + 1) * (per_frame + overhead) > budget
        cases += 1
out['video_budget_feasibility'] = {'capacities_without_overhead': capacities,
    'hypothetical_4_tokens_timestamp_cap_at_128': budget // 132,
    'boundary_pairs_checked': cases,
    'scope': 'Timestamp cost and budget inclusion are hypothetical, not tokenizer/API measurements.'}

# Uniform samples can preserve the time span and still miss a brief event.
interval = (F(28, 100), F(36, 100))
hits = {}
for rate in [1, 2, 5, 10]:
    samples = [F(k, rate) for k in range(2 * rate)]
    hits[str(rate)] = any(interval[0] <= t < interval[1] for t in samples)
assert hits == {'1': False, '2': False, '5': False, '10': True}
out['uniform_sampling_counterexample'] = {'event_seconds': ['0.28', '0.36'],
    'duration_seconds': 2, 'sample_start_seconds': 0, 'hit_by_fps': hits,
    'scope': 'Constructed discrete schedule, not a decoded video or empirical model test.'}

# Distinct benchmark aggregation policies have different answers.
summary = {}
for kind in ['vision', 'video']:
    wins, ties, thinking_wins, nonthinking_wins = [], [], [], []
    for name, t, n, other, direction in data[kind]:
        choose = max if direction == 'max' else min
        best = choose(t, n)
        succeeds = (lambda a, b: a >= b) if direction == 'max' else (lambda a, b: a <= b)
        if succeeds(best, other):
            wins.append(name)
        if best == other:
            ties.append(name)
        if succeeds(t, other):
            thinking_wins.append(name)
        if succeeds(n, other):
            nonthinking_wins.append(name)
    summary[kind] = {'rows': len(data[kind]), 'either_mode_top_including_ties': len(wins),
        'ties': ties, 'top_rows': wins, 'thinking_mode_top': len(thinking_wins),
        'nonthinking_mode_top': len(nonthinking_wins)}
gui_top = [name for name, seed, other in data['gui'] if seed >= other]
summary['gui'] = {'rows': len(data['gui']), 'thinking_mode_top': len(gui_top), 'top_rows': gui_top}
assert [summary[k]['rows'] for k in ['vision', 'video', 'gui']] == [34, 19, 7]
assert [summary[k]['either_mode_top_including_ties'] for k in ['vision', 'video']] == [21, 14]
assert len(gui_top) == 3 and summary['vision']['ties'] == ['MMVP']
summary['overall'] = {'rows': 60, 'either_mode_top_including_ties': 38,
    'strict_top_excluding_ties': 37,
    'scope': 'Reaggregation of rounded, mixed-protocol, historical reported tables; not independent benchmark reproduction.'}
out['benchmark_row_and_direction_audit'] = summary

assert sum(x[1] for x in data['internal']) == Dec('1')
weighted = [sum(row[1] * row[col] for row in data['internal']) for col in range(2, 7)]
# Rounded component scores can move weighted totals by up to 0.05, plus 0.05 final rounding.
discrepancies = [v - t for v, t in zip(weighted, data['displayed_internal_totals'])]
assert all(abs(x) <= Dec('0.1') for x in discrepancies)
out['internal_weighted_totals'] = {'weights_sum': '1.00', 'categories': 13,
    'from_displayed_components': [str(x) for x in weighted],
    'displayed_totals': [str(x) for x in data['displayed_internal_totals']],
    'difference': [str(x) for x in discrepancies],
    'scope': 'Rounded component arithmetic; no invented unrounded scores or judge outputs.'}

for _, common, rare, avg in data['long_tail']:
    assert (common + rare) / 2 == avg
a = data['long_tail'][1]
b = data['long_tail'][2]
mix = {}
for common_weight in [Dec('0.5'), Dec('0.8')]:
    mix[str(common_weight)] = [str(row[1] * common_weight + row[2] * (1 - common_weight)) for row in [a, b]]
assert Dec(mix['0.5'][1]) > Dec(mix['0.5'][0])
assert Dec(mix['0.8'][1]) < Dec(mix['0.8'][0])
out['long_tail_tradeoff'] = {'macro_means_match': 3, 'hypothetical_common_weights': mix,
    'Max1k_to_Max100_delta_common': str(b[1] - a[1]), 'delta_rare': str(b[2] - a[2]),
    'scope': 'Chosen target-distribution weights, not inferred sample sizes from benchmark names.'}

# Fixed N makes C=A/N**alpha constant, not zero. Constructive counterexample.
def retained(d):
    return F(1, 2) + F(2, d)
def omitted(d):
    return F(2, d)
assert retained(4) == 1 and omitted(4) == F(1, 2)
assert all(retained(d) - omitted(d) == F(1, 2) for d in [1, 4, 100, 1000000])
chart = lambda x: Dec('0.0968') * x + Dec('0.7139')
assert chart(Dec('2.1')) < 1 and chart(Dec('4')) > 1
out['scaling_scope_counterexamples'] = {'C': '1/2', 'B': 2, 'beta': 1,
    'D4_retained': '1', 'D4_omitted': '1/2', 'ChartQA_at_negative_log_loss_2_1': str(chart(Dec('2.1'))),
    'invalid_extrapolation_at_4': str(chart(Dec('4'))),
    'scope': 'Symbolic/finite counterexamples, not fitted empirical scaling curves; log base is not assumed.'}

retained_counts = [k for k in range(17) if 0 < F(k, 16) <= F(3, 4)]
assert retained_counts == list(range(1, 13))
out['STEM_rejection_boundary'] = {'trials_per_prompt': 16,
    'retained_correct_counts': retained_counts, 'rejected': [0, 13, 14, 15, 16],
    'scope': 'Observed SFT sample fraction is not a true task success probability.'}

sets = [[F(0), F(0), F(1), F(1)], [F(0), F(1, 2), F(1, 2), F(1)]]
gaps, variances = [], []
for values in sets:
    mean = sum(values) / len(values)
    gaps.append(max(values) - mean)
    variances.append(sum((v - mean) ** 2 for v in values) / len(values))
assert gaps[0] == gaps[1] and variances[0] != variances[1]
out['reward_spread_not_variance'] = {'max_minus_mean': [str(x) for x in gaps],
    'population_variances': [str(x) for x in variances], 'source_page': 18}

pairs_a = [(1, 1), (1, 1), (1, 0), (0, 1)]
pairs_b = [(1, 1), (1, 1), (1, 1), (0, 0)]
flat = lambda pairs: F(sum(sum(p) for p in pairs), 2 * len(pairs))
paired = lambda pairs: F(sum(all(p) for p in pairs), len(pairs))
assert flat(pairs_a) == flat(pairs_b) == F(3, 4)
assert paired(pairs_a) == F(1, 2) and paired(pairs_b) == F(3, 4)
out['MMVP_pairwise_scoring'] = {'sample_level_both': '3/4', 'pair_level_A': '1/2',
    'pair_level_B': '3/4', 'scope': 'Eight invented binary answers per case, not actual MMVP predictions.'}

costs = [9, 8, 7, 6, 5, 4]
loads = [0, 0, 0]
for cost in costs:
    i = min(range(3), key=lambda j: loads[j])
    loads[i] += cost
naive = [sum(costs[i:i+2]) for i in range(0, 6, 2)]
assert loads == [13, 13, 13] and naive == [17, 13, 9] and sum(loads) == sum(costs)
out['greedy_load_balance'] = {'abstract_costs': costs, 'greedy_loads': loads,
    'contiguous_pair_loads': naive, 'scope': 'Toy work units, no runtime/GPU/FLOPs measurement or optimality guarantee.'}

result = {'status': 'passed', 'groups': len(out), 'results': out,
    'source_input_sha256': hashlib.sha256((D/'check-inputs.json').read_bytes()).hexdigest(),
    'upstream_code_runs': 0, 'model_calls': 0, 'training_runs': 0, 'GPU_runs': 0,
    'figures_reconstructed_as_empirical_data': 0}
dest = D / (sys.argv[1] if len(sys.argv) > 1 else 'mechanisms-v1.json')
with dest.open('x', encoding='utf-8', newline='\n') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps({'status': result['status'], 'groups': len(out),
    'benchmark_rows': 60, 'historical_top_including_ties': 38, 'model_calls': 0}))
