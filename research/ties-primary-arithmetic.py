"""Original tiny TIES arithmetic and read-only probes of selected pure functions.

No model objects, upstream imports, training, datasets, or network requests.
The Fraction oracle does not call the official helper. The source probe compiles
only four fully read function definitions; it never imports the upstream module.
"""
from __future__ import annotations

import argparse
import ast
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import platform

import torch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / '.references/ties-primary/fixed-code/44e7891fc84f3de7e4caa52664cd864ca3715e91/src/utils/merge_utils.py'
FUNCTIONS = {'topk_values_mask', 'resolve_zero_signs', 'resolve_sign', 'disjoint_merge'}


def sign(x):
    return (x > 0) - (x < 0)


def independent_mean(rows):
    """Fraction oracle for mass election, global fallback, and dis-mean.

Explicitly mirrors the documented fixed implementation's residual-zero negative
branch, not an assertion that the paper uniquely specifies that choice.
"""
    columns = list(zip(*[[F(v) for v in row] for row in rows]))
    elected = [sign(sum(col, F(0))) for col in columns]
    fallback = sign(sum(elected))
    resolved = [s if s else fallback for s in elected]
    members = [[x for x in col if (x > 0 if s > 0 else x < 0)]
               for col, s in zip(columns, resolved)]
    means = [sum(xs, F(0)) / max(1, len(xs)) for xs in members]
    return elected, resolved, [len(xs) for xs in members], means


def independent_threshold(row, keep):
    q = F(keep)
    if q > 1:
        q /= 100
    rank = len(row) - int(len(row) * q)
    if not 1 <= rank <= len(row):
        raise ValueError('one-based kth rank outside 1..d')
    cutoff = sorted(abs(F(v)) for v in row)[rank-1]
    return [F(v) if abs(F(v)) >= cutoff else F(0) for v in row], rank


def exact_count_trim(row, keep):
    """A declared teaching alternative: floor(d*keep), stable index tiebreak."""
    count = int(len(row) * F(keep))
    retained = set(sorted(range(len(row)), key=lambda i: (-abs(F(row[i])), i))[:count])
    return [F(v) if i in retained else F(0) for i, v in enumerate(row)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        parser.error('refuse to overwrite existing output')
    tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
    chosen = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in FUNCTIONS]
    assert {n.name for n in chosen} == FUNCTIONS
    scope = {'torch': torch}
    exec(compile(ast.Module(body=chosen, type_ignores=[]), str(SOURCE), 'exec'), scope)
    checks = []
    details = {}

    def check(name, condition):
        if not bool(condition):
            raise AssertionError(name)
        checks.append(name)

    cases = {
        'mass_not_vote': [[4], [-1], [-1]],
        'different_coordinate_denominators': [[4, 0, -2], [2, 3, -4], [0, 0, 1]],
        'tie_with_positive_elsewhere': [[2, 3], [-2, 1]],
        'tie_with_negative_elsewhere': [[2, -3], [-2, -1]],
        'tie_global_still_zero': [[2, 1, -1], [-2, 1, -1]],
        'tie_single_coordinate': [[2], [-2]],
        'all_zero': [[0, 0], [0, 0]],
    }
    for name, rows in cases.items():
        initial, resolved, counts, expected = independent_mean(rows)
        x = torch.tensor(rows, dtype=torch.float64)
        actual_sign = scope['resolve_sign'](x, 'mass')
        actual = scope['disjoint_merge'](x, 'dis-mean', actual_sign)
        check(name + '_source_equals_fraction', actual.tolist() == [float(v) for v in expected]
              and actual_sign.tolist() == resolved)
        details[name] = {'input': rows, 'initial_signs': initial, 'resolved_signs': resolved,
                         'nonzero_aligned_counts': counts, 'merged_delta_exact': [str(v) for v in expected],
                         'source_result': actual.tolist()}
    check('mass_majority_negative_but_sum_positive', details['mass_not_vote']['source_result'] == [4])
    check('denominators_are_2_1_2', details['different_coordinate_denominators']['nonzero_aligned_counts'] == [2, 1, 2])
    check('global_tie_goes_negative_in_fixed_source', details['tie_single_coordinate']['source_result'] == [-2])
    check('other_coordinate_changes_zero_sum_choice', details['tie_with_positive_elsewhere']['source_result'][0] == 2
          and details['tie_with_negative_elsewhere']['source_result'][0] == -2)

    trims = [( [1, 2, 3, 4], '0.5'), ([1, 2, 3, 4], '50'),
             ([1, -2, 2, -2], '0.5'), ([1, 2, 3, 4], '0'),
             ([0, 0, 0, 0], '0.5')]
    trim_details = []
    for index, (row, k) in enumerate(trims):
        expected, rank = independent_threshold(row, k)
        actual, density, mask = scope['topk_values_mask'](torch.tensor([row], dtype=torch.float64), float(k), True)
        check(f'threshold_{index}_source_equals_sorted_oracle', actual[0].tolist() == [float(v) for v in expected])
        trim_details.append({'input': row, 'K': k, 'kth_rank': rank, 'actual': actual.tolist(),
                             'mask_density': density.tolist(), 'nonzero_count': int(actual.count_nonzero()),
                             'exact_count_alternative': [str(v) for v in exact_count_trim(row, F(k)/100 if F(k)>1 else F(k))]})
    check('keep50_retains_three_of_four', trim_details[0]['nonzero_count'] == 3)
    check('keep0_still_retains_largest', trim_details[3]['actual'] == [[0., 0., 0., 4.]])
    check('mask_density_is_not_nonzero_density', trim_details[4]['mask_density'] == [1.] and trim_details[4]['nonzero_count'] == 0)
    failures = {}
    for k in [1., 100.]:
        try:
            scope['topk_values_mask'](torch.tensor([[1.,2.,3.,4.]]), k)
        except RuntimeError as error:
            failures[str(k)] = str(error)
        else:
            raise AssertionError('expected kthvalue zero-rank failure')
        check(f'K{k}_zero_rank_is_rejected_by_torch', 'kthvalue' in failures[str(k)])
    try:
        scope['topk_values_mask'](torch.tensor([1.,2.,3.,4.]), .5)
    except (IndexError, RuntimeError) as error:
        failures['one_dimensional'] = str(error)
    check('one_dimensional_reduction_error_observed', 'one_dimensional' in failures)

    rows = [[4, 0, -2], [2, 3, -4], [0, 0, 1]]
    x = torch.tensor(rows, dtype=torch.float64)
    out = scope['disjoint_merge'](x, 'dis-mean', scope['resolve_sign'](x, 'mass'))
    perm = [2,0,1]
    permuted = x[:,perm]
    check('shared_coordinate_permutation_commutes', torch.equal(
        scope['disjoint_merge'](permuted, 'dis-mean', scope['resolve_sign'](permuted,'mass')), out[perm]))
    check('task_order_permutation_commutes', torch.equal(
        scope['disjoint_merge'](x[[2,0,1]], 'dis-mean', scope['resolve_sign'](x[[2,0,1]],'mass')), out))
    wrong_average = x.mean(0)
    check('plain_average_is_different', not torch.equal(out, wrong_average))
    theta0 = [F(10), F(-2), F(7)]
    delta = independent_mean(rows)[-1]
    lam = F(1,2)
    merged = [base + lam*d for base,d in zip(theta0,delta)]
    check('scale_delta_only_hand_value', merged == [F(23,2),F(-1,2),F(11,2)])
    check('scaling_whole_checkpoint_is_different', merged != [lam*(base+d) for base,d in zip(theta0,delta)])
    # Original counterexample: same two-layer linear function, permuted hidden units.
    # Branch A u=(1,0),v=(1,0); branch B u=(0,1),v=(0,1). Both y=x.
    # Coordinate-mean u=v=(1/2,1/2), so y=x/2.
    check('hidden_permutation_same_function_but_naive_merge_changes_it', F(1,2)**2 + F(1,2)**2 == F(1,2))
    table9_row = [F(s) for s in ['73.3','93.5','68.2','76.5','93.7','55.5','56.9']]
    table14_row = [F(s) for s in ['21.9','34.4','24.6','40.6','59.4','18.8']]
    report = {
        'kind': 'original scalar mechanism/source probes, not model performance reproduction',
        'environment': {'python':platform.python_version(),'torch':torch.__version__,'device':'cpu','dtype':'float64'},
        'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'selected_functions': sorted(FUNCTIONS), 'checks': checks, 'count':len(checks),
        'cases': details, 'trim_cases': trim_details, 'expected_source_failures': failures,
        'lambda_example': {'theta0':[str(v) for v in theta0], 'lambda':str(lam),'result':[str(v) for v in merged]},
        'printed_table_recalculations': {
            'table1_69.7_minus_73.2': str(F('69.7')-F('73.2')),
            'table7_67.7_minus_66.4': str(F('67.7')-F('66.4')),
            'table9_TA_no_validation_seven_printed_cells_mean': float(sum(table9_row)/7),
            'table14_TA_six_printed_cells_mean': float(sum(table14_row)/6),
            'caveat':'Printed-cell arithmetic does not reconstruct hidden unrounded scores or author selection.'}}
    text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if args.output is None:
        print(text, end='')
    else:
        with args.output.open('x', encoding='utf-8', newline='\n') as out:
            out.write(text)
        print(json.dumps({'output':str(args.output),'checks':len(checks)}))


if __name__ == '__main__':
    main()
