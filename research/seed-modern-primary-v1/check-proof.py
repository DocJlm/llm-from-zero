from pathlib import Path
import hashlib, importlib.util, itertools, json, platform, sys, time
from fractions import Fraction as F

D = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('proof_reference', D / 'proof-reference.py')
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
output_name = sys.argv[1] if len(sys.argv) > 1 else 'checks-v2'
assert output_name.startswith('checks-v') and output_name[8:].isdigit()
OUT = D / output_name; OUT.mkdir(exist_ok=False)
records = []


def write(name, value):
    with (OUT / name).open('x', encoding='utf8', newline='\n') as f:
        json.dump(value, f, ensure_ascii=False, indent=2); f.write('\n')


def check(name, ok, detail):
    assert ok, (name, detail)
    records.append({'name': name, 'passed': True, 'detail': detail})


start = time.perf_counter()
state_count = world_evaluations = mixed = 0
depth_counts = {str(i): 0 for i in range(4)}
trace_digest = hashlib.sha256()
for intervals in itertools.product(p.INTERVALS, repeat=3):
    worlds = p.enumerate_worlds(intervals)
    for marked in itertools.product((False, True), repeat=3):
        for total_limit, marked_minimum in itertools.product(range(7), repeat=2):
            state = (intervals, marked, total_limit, marked_minimum)
            labels = p.oracle_labels(worlds, marked, total_limit, marked_minimum)
            expected = 'PASS' if all(labels) else 'FAIL' if not any(labels) else 'UNRESOLVED'
            actual = p.public_support(*state)
            assert actual == expected, state
            planned = p.minimax(*state)
            independent = p.oracle_tree(worlds, labels)
            assert planned == independent, (state, planned, independent)
            trace_digest.update(json.dumps([state, actual, planned], separators=(',', ':')).encode() + b'\n')
            state_count += 1
            world_evaluations += len(worlds)
            mixed += expected == 'UNRESOLVED'
            depth_counts[str(planned[0])] += 1
check('all_three_box_support', state_count == 84672, {'states': state_count, 'world_evaluations': world_evaluations})
check('all_three_box_optimal_query_trees', sum(depth_counts.values()) == state_count,
      {'states': state_count, 'depth_histogram': depth_counts, 'mixed_states': mixed,
       'canonical_state_trace_sha256': trace_digest.hexdigest(), 'trace_stored': False})

fixtures = [
    (((1,1),(2,2),(0,2)), (False,False,False), 4, 0),
    (((0,2),(0,2),(0,2)), (True,False,True), 3, 2),
    (((0,1),(1,2),(0,2)), (False,True,False), 3, 2),
    (((0,2),(0,2),(0,2)), (True,True,True), 2, 3),
    (((0,1),(1,2),(0,2)), (True,True,True), 6, 0),
    (((0,2),(0,2),(0,2),(0,2)), (True,False,True,False), 4, 2),
    (((0,2),(0,2),(0,2),(0,2),(0,2),(0,2)), (True,False,True,False,True,False), 6, 3),
]
episodes = []; no_query_mixed = 0; causal_keys = {}; initial_pairs = []
for fixture_id, state in enumerate(fixtures):
    worlds = p.enumerate_worlds(state[0]); expected_depth = p.minimax(*state)[0]
    worst_observed = 0
    for w in worlds:
        for budget in (0, 1, 2, 3, 6):
            episode = p.run_reference(*state, w, budget)
            assert episode['budget_compliant']
            if budget >= expected_depth:
                assert episode['truth_correct'] and episode['evidence_sufficient']
            if episode['answer'] != 'UNKNOWN':
                assert episode['truth_correct'] and episode['evidence_sufficient']
            if budget == 0 and p.public_support(*state) == 'UNRESOLVED':
                no_query_mixed += 1
                assert not episode['evidence_sufficient']
            if budget == 6:
                worst_observed = max(worst_observed, episode['queries'])
            visible = state[0]
            for observation in episode['observations']:
                key = (fixture_id, visible)
                if key in causal_keys:
                    assert causal_keys[key] == observation['index']
                causal_keys[key] = observation['index']
                visible = p.reveal(visible, observation['index'], observation['value'])
            episodes.append({'fixture': fixture_id, 'world': w, **episode})
    assert worst_observed == expected_depth, (fixture_id, worst_observed, expected_depth)
    truth = p.oracle_labels(worlds, *state[1:])
    if any(truth) and not all(truth):
        a, b = worlds[truth.index(True)], worlds[truth.index(False)]
        initial_pairs.append({'fixture': fixture_id, 'pass_world': a, 'fail_world': b,
                              'public_input_identical': True, 'no_query_supported_successes': 0,
                              'max_balanced_pair_expected_accuracy': '1/2'})
check('fixture_all_worlds_all_budgets', True, {'fixtures': len(fixtures), 'episodes': len(episodes), 'budgets': [0,1,2,3,6]})
check('fixture_worst_case_depth_attained', True, {'fixtures': len(fixtures)})
check('same_visible_history_same_action', True, {'distinct_visible_history_keys': len(causal_keys)})
check('unresolved_zero_queries_cannot_prove', no_query_mixed > 0, {'episodes': no_query_mixed})
write('fixture-episodes.json', episodes)
write('opposite-world-pairs.json', initial_pairs)
for q in (F(0), F(1,4), F(1,2), F(1)):
    assert (q + 1 - q) / 2 == F(1,2)
check('balanced_opposite_world_accuracy', True, {'probability_of_guess_PASS': ['0','1/4','1/2','1'], 'accuracy': '1/2', 'scope': 'same observed input, balanced pair, no new evidence'})

invalid = [
    ('interval_bool', lambda: p.public_support(((False,1),), (True,), 1, 1)),
    ('interval_out_of_domain', lambda: p.public_support(((0,3),), (True,), 1, 1)),
    ('mark_not_bool', lambda: p.public_support(((0,2),), (1,), 1, 1)),
    ('threshold_bool', lambda: p.public_support(((0,2),), (True,), True, 1)),
    ('threshold_out_of_domain', lambda: p.public_support(((0,2),), (True,), 3, 1)),
    ('reveal_negative_index', lambda: p.reveal(((0,2),), -1, 1)),
    ('reveal_bool_index', lambda: p.reveal(((0,2),), True, 1)),
    ('reveal_outside_interval', lambda: p.reveal(((0,1),), 0, 2)),
    ('world_not_compatible', lambda: p.run_reference(*fixtures[0], (1,2,3), 2)),
    ('budget_negative', lambda: p.run_reference(*fixtures[0], (1,2,1), -1)),
]
for name, fn in invalid:
    try: fn()
    except ValueError: pass
    else: raise AssertionError(name)
check('invalid_public_inputs_rejected', True, {'cases': [name for name, _ in invalid]})

penalty = F(1,1000) * (80 - 8)
check('original_utility_fast_case', F(85,100) - F(80,100) < penalty, {'gain': '0.05', 'extra_cost_penalty': str(penalty)})
check('original_utility_slow_case', F(90,100) - F(45,100) > penalty, {'gain': '0.45', 'extra_cost_penalty': str(penalty)})
check('original_utility_tie', F(872,1000)-F(8,10) == penalty, {'decision': 'equal utility, tie policy must be defined'})
scores = {
    'Seed1.6-Thinking': ([128,141,144,90,69,76,94,92,84],648,683),
    'Gemini-2.5-Pro-0605': ([126,140,141,89,82,77,78,84,82],655,651),
    'DeepSeek-R1-0528': ([118,145,143,62,72,75,79,67,79],615,631),
    'Claude-Sonnet-4': ([117,128,142,74,61,76,92,78,76],598,633),
    'OpenAI-o3-high-0416': ([95,136,140,65,66,77,90,84,80],579,625),
}
for name, (values, science, humanities) in scores.items():
    assert sum(values[:6]) == science
    assert sum(values[:3]) + sum(values[6:]) == humanities
check('chinese_chart_gaokao_five_model_totals', True, {'reported_values_only_not_rerun': scores, 'subject_order': ['Chinese','math','English','physics','chemistry','biology','geography','history','politics']})
check('gaokao_retest_delta', 676-648 == 28, {'actual_subtraction': 28, 'Chinese_wording': '近30', 'English_wording': 'additional30'})
check('MMLU_quality_cost_tradeoff', F(910,10) - F(922,10) == -F(12,10),
      {'quality_delta_percentage_points': '-1.2', 'reported_CoT_mean_reduction_fraction': str(F(719-417,719)), 'conditional_mean_denominator_unresolved': True})
check('parallel_BeyondAIME_delta', F(640,10)-F(563,10) == F(77,10), {'delta_percentage_points': '7.7', 'rounded_report': '8'})
video_curves = {'VideoMME': ([86.6,87.5,87.3,87.8],[81.9,82.2,82.6,82.9]),
                'CGBench': ([60.9,61.8,63.0,62.4],[55.3,56.3,57.3,57.8]),
                'LongVideoBench': ([70.2,72.7,73.0,73.0],[59.9,61.6,64,64.6])}
check('video32K_new_vs80K_previous', all(a[0]>b[-1] for a,b in video_curves.values()), {'curves_reported_not_measured': video_curves})
check('video_budget_not_all_monotone', video_curves['VideoMME'][0][2]<video_curves['VideoMME'][0][1] and video_curves['CGBench'][0][3]<video_curves['CGBench'][0][2], {'x_axis': 'maximum allowed video tokens, not actual consumption'})
costs = [F(x) for x in ['10','18','9.1','238','10.1','188','9','350','16.1']]
check('travel_example_addition_only', sum(costs) == F('848.3'), {'sum': '848.3', 'dinner_budget_only': 360, 'venue_receipts_or_bookings_verified': False})
check('average_vs_oracle_best', F(sum([0,0,1,0,0]),5)==F(1,5) and max([0,0,1,0,0])==1, {'average': '1/5', 'best_known_by_oracle': 1})
shape_terms = {'input_embedding': 64*64, 'output_head': 64*64,
               'two_layers_Q_weight_bias': 2*(64*128+128),
               'two_layers_KV_weight_bias': 2*2*(64*32+32),
               'two_layers_O_weight': 2*128*64,
               'two_layers_SwiGLU': 2*3*64*128,
               'two_norms_per_layer': 2*2*64, 'final_norm': 64}
check('planned_parameter_arithmetic', sum(shape_terms.values())==99008,
      {'terms': shape_terms, 'total': sum(shape_terms.values()), 'model_instantiated': False})
write('checks.json', records)
write('source-lock.json', [{ 'path': f.name, 'sha256': hashlib.sha256(f.read_bytes()).hexdigest(), 'bytes': f.stat().st_size }
                          for f in [D/'proof-reference.py', D/'check-proof.py', D/'experiment-design.md']])
summary = {'passed': True, 'grouped_checks': len(records), 'states': state_count,
           'world_evaluations_for_support': world_evaluations, 'fixture_episodes': len(episodes),
           'seconds': time.perf_counter()-start, 'python': sys.version, 'platform': platform.platform(),
           'neural_calls': 0, 'backward_calls': 0, 'optimizer_updates': 0,
           'full_5632_task_dataset_created': False, 'complete_Lab159_implemented': False,
           'full_training_or_GPU_run': False, 'model_parameters_instantiated': 0}
write('summary.json', summary); print(json.dumps(summary, ensure_ascii=False))
