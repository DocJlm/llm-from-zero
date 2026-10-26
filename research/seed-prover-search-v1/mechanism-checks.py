"""Original finite/analytic probes; not Lean or neural-model reproduction.

The only executed upstream code is the pure parse_have function, extracted
from the pinned file's AST without importing its module or dependencies.
"""
from pathlib import Path
from fractions import Fraction as F
import ast
import hashlib
import json
import math
import re

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
C = R / '.references' / D.name
results = {}

def read(rel):
    return json.loads((C / rel).read_bytes())

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

# 1: A depth bonus can reverse rankings; root is a separate queue entry.
paths = {'short': [-1.0], 'long': [-0.6, -0.6]}
rankings = {}
for alpha in [0, 0.5, 1, 2]:
    scores = {k: sum(v) / len(v) ** alpha for k, v in paths.items()}
    rankings[str(alpha)] = {'scores': scores, 'best': max(scores, key=scores.get)}
assert rankings['0']['best'] == 'short' and rankings['0.5']['best'] == 'long'
# Same number of tactics, but token averaging can reverse raw-joint ranking.
tokens = {'A': [[-0.2] * 10], 'B': [[-0.3]]}
raw = {k: sum(map(sum, v)) for k, v in tokens.items()}
means = {k: sum(sum(t) / len(t) for t in v) for k, v in tokens.items()}
assert max(raw, key=raw.get) == 'B' and max(means, key=means.get) == 'A'
results['search_priority'] = {'depth_examples': rankings, 'root_priority': 0,
    'raw_joint_scores': raw, 'sum_tactic_token_mean_scores': means,
    'note': 'BFS2 implementation uses tactic token means before depth normalization; these are synthetic paths.'}

# 2: PPL is an exponential, not the plotted negative log score itself.
nll = [-math.log(0.5), -math.log(0.25)]
ppl = math.exp(sum(nll) / len(nll))
assert math.isclose(ppl, math.sqrt(8))
ties = [0, 0, 1, 1, 2, 3, 4, 4, 5, 5]
rank_trim = ties[1:-1]
strict_cut = [x for x in ties if ties[1] < x < ties[-2]]
assert len(rank_trim) == 8 and len(strict_cut) == 6
results['nll_ppl_and_filter_ties'] = {'mean_nll': sum(nll) / 2, 'ppl': ppl,
    'rank_trim_count': len(rank_trim), 'strict_value_cut_count': len(strict_cut),
    'note': 'Tie policies differ on this fixture. This does not infer unpublished training filters.'}

# 3: DPO loss uses the reference-relative margin. Check analytical derivative.
beta, preferred, rejected, ref_preferred, ref_rejected = 2.0, -0.4, -1.2, -0.8, -1.0
def loss(p):
    z = beta * ((p - rejected) - (ref_preferred - ref_rejected))
    return math.log1p(math.exp(-z))
margin = (preferred - rejected) - (ref_preferred - ref_rejected)
derivative = -beta / (1 + math.exp(beta * margin))
eps = 1e-5
numeric = (loss(preferred + eps) - loss(preferred - eps)) / (2 * eps)
assert math.isclose(numeric, derivative, rel_tol=1e-8)
assert loss(preferred + 0.01) < loss(preferred)
results['dpo_reference_margin'] = {'margin': margin, 'loss': loss(preferred),
    'derivative_preferred_logp': derivative, 'finite_difference': numeric,
    'note': 'An erroring tactic is a contextual negative, not a false theorem label.'}

# 4: Literal Algorithm 1 control flow on an all-failure trace.
def delta_literal(m, n):
    generated, checked = [], []
    for attempt in range(m):
        candidate = (attempt, 0)
        generated.append(candidate)
        for repair in range(n):
            checked.append(candidate)
            candidate = (attempt, repair + 1)
            generated.append(candidate)
    return {'m': m, 'n': n, 'generations': len(generated), 'verifications': len(checked),
            'unverified_candidates': [list(x) for x in generated if x not in checked]}
traces = [delta_literal(1, 1), delta_literal(3, 2), delta_literal(4, 4)]
for x in traces:
    assert x['generations'] == x['m'] * (x['n'] + 1)
    assert x['verifications'] == x['m'] * x['n']
    assert len(x['unverified_candidates']) == x['m']
results['delta_literal_pseudocode'] = {'all_failure_traces': traces,
    'optional_informal_generation': 'additional, excluded above',
    'note': 'A paper-pseudocode count discrepancy; NOT a run or diagnosis of the unpublished Delta agent.'}

# 5: Maximum cost among successes is not a cap on failed tasks or total cost.
costs = [{'solved': True, 'calls': 12}, {'solved': True, 'calls': 20},
         {'solved': False, 'calls': 100}]
max_success = max(x['calls'] for x in costs if x['solved'])
assert max_success == 20 and sum(x['calls'] for x in costs) == 132
results['budget_estimands'] = {'synthetic_tasks': costs, 'max_success_calls': max_success,
    'max_all_calls': 100, 'total_calls': 132, 'bfs1_candidate_bound': 2048 * 2 * 600,
    'note': 'Calls, candidates, tokens, device-hours, and summed task wall-time require separate ledgers.'}

# 6: Separate intermediate status, final replay, statement identity, and axioms.
attempts = [('PROVED', False), ('PROVED', True), ('FAILED', False)]
assert sum(s == 'PROVED' for s, v in attempts) == 2
assert sum(v for s, v in attempts) == 1
prefix_old, prefix_new = ['have h1 : P', 'have h2 : Q'], ['have h1 : R', 'have h2 : Q']
assert prefix_old[:1] != prefix_new[:1]
identity_a = ('repoA', 'revA', 'A.lean', 'demo', 'planA')
identity_b = ('repoB', 'revB', 'B.lean', 'demo', 'planB')
assert identity_a != identity_b and identity_a[3] == identity_b[3]
results['validation_and_cache_contracts'] = {'status_proved': 2, 'final_replay_passed': 1,
    'same_name_different_full_identity': [identity_a, identity_b],
    'changed_proven_prefix_detected': True,
    'note': 'These are contract counterexamples, not exploit results. BFS2 counts final replay passes; its Python layer does not implement the prior-stage full axiom audit.'}

# 7: Execute one reviewed pure function only. No module import/API/Lean/Ray.
source = C / 'code/bfs2/src/plan/generate.py'
module = ast.parse(source.read_text('utf-8'))
fn = next(x for x in module.body if isinstance(x, ast.FunctionDef) and x.name == 'parse_have')
assert not fn.decorator_list
safe_tree = ast.Module(body=[fn], type_ignores=[])
namespace = {'re': re, 'List': list, '__builtins__': {'str': str}}
exec(compile(safe_tree, str(source) + ':isolated_parse_have', 'exec'), namespace)
parser = namespace['parse_have']
fixtures = {
    'plain': 'have h₁ : P\nhave h₂ : Q',
    'proof_body': 'have h : P := by exact hp',
    'wrapped': 'have h :\n  P',
    'code_fence': '```lean\nhave h : P\n```',
    'inner_assignment': 'have h : (let n := 1; n = 1)',
    'comment': '-- have ghost : False\nhave real : True',
    'empty': 'no declarations',
}
parsed = {k: {'input': v, 'output': parser(v)} for k, v in fixtures.items()}
assert parsed['plain']['output'] == ['have h₁ : P', 'have h₂ : Q']
assert parsed['proof_body']['output'] == ['have h : P']
assert parsed['wrapped']['output'] == ['have h : P']
assert parsed['code_fence']['output'] == ['have h : P ```']
assert parsed['inner_assignment']['output'] == ['have h : (let n']
assert parsed['comment']['output'] == ['have ghost : False', 'have real : True']
assert parsed['empty']['output'] == []
results['isolated_upstream_parser'] = {'source_sha256': digest(source), 'cases': parsed,
    'functions_executed': ['parse_have'], 'module_imported': False,
    'note': 'Regex boundary failures are reproduced; downstream Lean plan validation was not run and may reject them.'}

# 8: Read-only fixture reconciliation; preserve upstream inputs byte for byte.
dojo = [json.loads(x) for x in (C / 'code/bfs2/src/data/demo_dojo.jsonl').read_text().splitlines()]
statements = [json.loads(x) for x in (C / 'code/bfs2/src/data/demo_statements.jsonl').read_text('utf-8').splitlines()]
plans = read('code/bfs2/src/data/demo_plan.json')
assert {x['full_name'] for x in dojo} == {x['id'] for x in statements} == set(plans)
by_name = {x['full_name']: x for x in dojo}
split_mismatch = [x['id'] for x in statements if x['split'] != by_name[x['id']]['split']]
missing_have = [{'id': name, 'index': i, 'value': step} for name, obj in plans.items()
                for i, step in enumerate(obj['plan']) if not step.startswith('have ')]
assert split_mismatch == ['amc12a_2008_p25']
assert missing_have == [{'id': 'mathd_algebra_17', 'index': 5, 'value': 'h_final_eq : 1 + a = 9'}]
assert all(x['commit'] == 'YOUR_COMMIT_HASH' for x in dojo)
counts = {k: len(v['plan']) for k, v in plans.items()}
assert sum(counts.values()) == 60 and len(plans) == 7
results['demo_input_reconciliation'] = {'tasks': 7, 'plan_entries': 60, 'per_task': counts,
    'split_mismatch': split_mismatch, 'missing_have': missing_have, 'placeholder_revisions': 7,
    'note': 'Input audit only; no plan or theorem was Lean-checked.'}

# 9: Independent exact arithmetic supports explanations, not full proofs.
bezout = [-2 * (21 * n + 4) + 3 * (14 * n + 3) for n in range(-100, 101)]
assert set(bezout) == {1}
product = F(1)
for k in range(5, 125):
    product *= F(k * k - 1, k * k - 4)
assert product == F(41, 21)
tails = []
for k in range(1, 65):
    tail = sum((F(1, 2 ** i) for i in range(1, k)), F(0))
    bound = 1 - F(1, 2 ** (k - 1))
    assert tail == bound < 1
    tails.append(str(tail))
square_sum = 27 ** 2 - 2 * 180
assert square_sum == 369
sin2, cos2 = F(5, 13), F(-12, 13)
trig_ratio = (6 + sin2) / (1 + cos2)
assert trig_ratio == 83
results['exact_math_examples'] = {'bezout_integer_sample_count': len(bezout),
    'telescoping_product_5_to_124': str(product), 'geometric_tail_k_1_to_64': tails,
    'square_sum': square_sum, 'tan5_ratio': str(trig_ratio),
    'note': 'Finite integer samples and exact rational examples are not Lean verification or empirical model results.'}

# 10: Four witnessed regions do not bound the total number of roots.
roots = {-4, -3, -1, 1, 3}
regions = [(-5, -2), (-2, 0), (0, 2), (2, 4)]
witness_counts = [sum(a < x < b for x in roots) for a, b in regions]
assert all(x >= 1 for x in witness_counts) and len(roots) == 5
results['cardinality_and_rounded_scores'] = {'four_region_witness_counts': witness_counts,
    'total_roots_in_counterexample': len(roots),
    'rounded_count_arithmetic_only': {str(n): 100 * n / 244 for n in [178, 232, 234]},
    'note': 'Rounded percentages suggest counts but do not establish equal benchmark revisions; a repeat-run mean is not one integer success count.'}

# 11: Actual byte-level duplicate mappings and fixed identities.
previous = R / '.references/seed-prover-primary-v1'
duplicates = []
for name in ['README.md', 'LICENSE']:
    left, right = C / 'code/delta' / name, previous / 'repo' / name
    assert left.read_bytes() == right.read_bytes()
    duplicates.append({'path': left.relative_to(R).as_posix(),
        'same_as': right.relative_to(R).as_posix(), 'sha256': digest(left)})
init = C / 'code/bfs2/src/__init__.py'
for sub in ['plan', 'search']:
    other = C / f'code/bfs2/src/{sub}/__init__.py'
    assert other.read_bytes() == init.read_bytes()
    duplicates.append({'path': other.relative_to(R).as_posix(),
        'same_as': init.relative_to(R).as_posix(), 'sha256': digest(other)})
license_old = (previous / 'repo/LICENSE').read_text('utf-8')
license_new = (C / 'code/bfs2/LICENSE').read_text('utf-8')
marker = 'END OF TERMS AND CONDITIONS'
assert ''.join(license_old.split(marker)[0].split()) == ''.join(license_new.split(marker)[0].split())
assert 'Copyright (c) 2023 LeanDojo Team' in license_new
hf = read('models/bfs1/metadata.json')
results['source_identity_and_deduplication'] = {'duplicates': duplicates,
    'Apache_terms_equal_ignoring_whitespace': True, 'BFS2_MIT_notice_present': True,
    'hf_model_id': hf['id'], 'hf_revision': hf['sha'],
    'BFS2_commit': read('code/bfs2/head.json')['sha'],
    'Delta_alias_commit': read('code/delta/head.json')['sha']}

out = {'status': 'passed', 'groups': len(results), 'results': results,
       'Lean_compilations': 0, 'model_calls': 0, 'training_runs': 0,
       'upstream_pipeline_runs': 0, 'isolated_upstream_functions_executed': 1,
       'scope': 'original analytic/finite checks and one isolated pure parser; no benchmark reproduction'}
with (D / 'mechanisms-v2.json').open('x', encoding='utf-8', newline='\n') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps(out, ensure_ascii=False, indent=2))
