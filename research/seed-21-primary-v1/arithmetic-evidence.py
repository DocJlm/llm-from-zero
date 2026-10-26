"""Exact source arithmetic and authored counterexamples; zero model calls."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
import hashlib
import json
import platform

D = Path(__file__).resolve().parent

def rational(x):
    return {'numerator': x.numerator, 'denominator': x.denominator, 'decimal': float(x)}

def repeated(rows):
    assert rows and len({len(row) for row in rows}) == 1
    assert all(type(x) is int and x in (0, 1) for row in rows for x in row)
    n, k = len(rows), len(rows[0])
    return {'mean': rational(F(sum(map(sum, rows)), n*k)),
            'any': rational(F(sum(any(row) for row in rows), n)),
            'all': rational(F(sum(all(row) for row in rows), n))}

source = {
    'gui_step_reduction': {
        'Turbo_27_5_to_22_3': rational((F('27.5')-F('22.3'))/F('27.5')*100),
        'Pro_28_2_to_24_2': rational((F('28.2')-F('24.2'))/F('28.2')*100),
        'card_claims_percent': [18.7, 16.0],
        'note': 'Card baselines/figure points also differ; no value silently repaired.'},
    'ClaudeCode_comparisons': {
        'Pro': {'n': 230, 'wins': 136, 'ties': 26, 'losses': 68,
                'win_all': rational(F(136,230)), 'net_win_all': rational(F(136-68,230))},
        'Turbo': {'n': 178, 'wins': 100, 'ties': 19, 'losses': 59,
                  'win_all': rational(F(100,178)), 'net_win_all': rational(F(100-59,178))}},
    'Trae_separate_81_of_167': rational(F(81,167)),
    'figure6_category_calls': sum([17,12,12,10,4,2,2]),
    'figure18_probes': sum([95,55,30,31,30]),
    'figure19_validation_precision_gate_95': [F(v)>=F('95') for v in ['94.8','94.1','94.5']],
    'figure20_SFT': {'listed_variants': 3+1+5, 'including_baseline': 1+3+1+5,
                     'claimed_total_experiments': 13, 'absolute_change': rational(F('.70')-F('.40')),
                     'relative_gain_percent': rational((F('.70')-F('.40'))/F('.40')*100)},
    'figure21_price_reduction_percent': rational((F(576)-F(296))/F(576)*100),
    'figure23_final_vs_torch': rational(F('8.03')/F('1.36')),
    'figure23_final_vs_FA3_reported': 1.0,
    'judge_agreement_235_of_262_candidate': {'value': rational(F(235,262)*100),
        'note': 'Matches displayed89.69 after rounding, not an observed confusion matrix.'}
}
stable = [[1,1,1],[1,1,1],[0,0,0]]
unstable = [[1,1,0],[1,0,1],[0,1,1]]
assert repeated(stable)['mean'] == repeated(unstable)['mean']
exhaustive = 0
for bits in product((0,1), repeat=9):
    rows = [bits[i:i+3] for i in range(0,9,3)]
    total = sum(bits)
    any_count = sum(any(row) for row in rows)
    all_count = sum(all(row) for row in rows)
    # Independent count bounds, including arrangements with identical totals.
    assert all_count*3 <= total <= any_count*3
    assert max(0,total-6) <= all_count <= total//3
    assert (total+2)//3 <= any_count <= min(3,total)
    exhaustive += 1
counts = [(2,2),(0,8),(5,10),(19,20)]
ratios = [F(p,n) for p,n in counts]
workspace = {'passed_total': 26, 'rubric_total': 40,
    'pooled_rubric_rate': rational(F(26,40)), 'mean_task_ratio': rational(sum(ratios)/4),
    'threshold_rates': {str(t): rational(F(sum(x>=F(t,100) for x in ratios),4))
                        for t in [30,50,70,90,100]}}
assert workspace['pooled_rubric_rate'] != workspace['mean_task_ratio']
program = [20,19,18,17,16,15,14,13]
program_result = {'tests_per_task':20, 'passed_per_task':program,
    'fully_passed_task_rate':rational(F(sum(p==20 for p in program),8)),
    'at_least_95_percent_task_rate':rational(F(sum(F(p,20)>=F(95,100) for p in program),8)),
    'mean_test_pass_rate':rational(sum(F(p,20) for p in program)/8)}
assert program_result['fully_passed_task_rate']['numerator'] == 1
assert program_result['at_least_95_percent_task_rate'] == rational(F(1,4))
# Aggregate alignment can hide total task-level disagreement.
reference = [1,1,0,0]
candidate = [0,0,1,1]
assert sum(reference) == sum(candidate)
alignment = {'reference':reference,'candidate':candidate,'score_delta':0,
             'per_task_agreement':rational(F(sum(a==b for a,b in zip(reference,candidate)),4))}
# Deterministic authored scores, not measured development or held-out results.
dev = [F(8,10),F(9,10),F(10,10)]
heldout = [F(8,10),F(7,10),F(6,10)]
winner = max(range(3),key=dev.__getitem__)
selection = {'dev':[rational(x) for x in dev],'heldout':[rational(x) for x in heldout],
             'selected_index_from_dev_only':winner, 'selected_heldout':rational(heldout[winner])}
gate = {'completion':rational(F(4,5)),'robustness':rational(F(1)),
        'safe_score':rational(F(4,5)*F(4,5)+F(1,5)),
        'unsafe_score':rational(F(0)),
        'note':'Toy binary safety gate. Original code/grader boundary not audited.'}
out = {'status':'passed','python':platform.python_version(),
       'source_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
       'source_arithmetic':source,
       'authored_counterexamples':{'same_mean_different_reliability':{'stable':stable,'unstable':unstable,
           'stable_metrics':repeated(stable),'unstable_metrics':repeated(unstable)},
           'unequal_rubrics':workspace,'program_thresholds':program_result,
           'aggregate_alignment':alignment,'validation_selection':selection,'safety_gate':gate},
       'exhaustive_binary_matrices':exhaustive,'model_calls':0,'upstream_benchmark_runs':0,
       'training_runs':0,'hardware_performance_measurements':0}
assert exhaustive == 512
target = D / 'arithmetic-v1.json'
with target.open('x',encoding='utf-8',newline='\n') as f:
    json.dump(out,f,ensure_ascii=False,indent=2); f.write('\n')
print(json.dumps({'status':'passed','counterexamples':6,'binary_matrices':exhaustive,
                  'model_calls':0},ensure_ascii=False))
