"""Read-only peer review of Lab 42; write only the requested review output.

No API/model/network calls. Mutations below affect temporary Python objects only.
Run with -B (the subprocess also receives PYTHONDONTWRITEBYTECODE=1).
"""
import argparse
from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
import itertools
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / 'labs/42-gemini-evaluation'
sys.path.insert(0, str(LAB))
import fixtures
import mechanisms as m
import run_lab


def source_hashes():
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in sorted(LAB.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}


def review():
    before = source_hashes()
    observations = []
    def record(name, **details):
        observations.append(dict(name=name, status='passed', **details))

    # Invoke the original suite unchanged. Its subprocesses inherit no-bytecode.
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    suite = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(LAB/'checks.py')],
                           cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8')
    assert suite.returncode == 0, suite.stdout + suite.stderr
    assert 'Ran 18 tests' in suite.stderr
    record('original_18_checks', returncode=suite.returncode, stdout=suite.stdout, stderr=suite.stderr)

    report = run_lab.build_report()
    reference = json.loads((LAB/'results/reference.json').read_text(encoding='utf-8'))
    assert report == reference
    record('full_reference_reproduction', all_json_fields_equal=True)

    # Hand enumeration, not a second implementation of choose_threshold.
    expected_trials = [(0,4,0), (.5,4,0), (.75,7,3), (1,6,5), (1.01,5,8)]
    got_trials = [(r['threshold'],r['correct'],r['extra_greedy_calls'])
                  for r in report['threshold_selection']['selection_trials']]
    assert got_trials == expected_trials
    assert [r['answer'] for r in report['validation']['rows']] == list('ABCD BDCD'.replace(' ',''))
    assert [r['answer'] for r in report['test']['rows']] == list('ACAD')
    assert report['validation']['routed_accuracy'] == float(Fraction(7,8))
    assert report['test']['routed_accuracy'] == float(Fraction(2,4))
    assert report['validation']['candidate_calls'] + report['validation']['extra_greedy_calls'] == 35
    assert report['test']['candidate_calls'] + report['test']['extra_greedy_calls'] == 18
    record('manual_threshold_answers_and_call_denominators', trials=expected_trials,
           validation_calls=35, test_calls=18,
           condition='Each authored candidate represents one generation; the optional greedy fallback adds one.')

    validation_ids = {r['id'] for r in fixtures.VALIDATION}
    test_ids = {r['id'] for r in fixtures.TEST}
    assert not validation_ids & test_ids
    assert not {id(r) for r in fixtures.VALIDATION} & {id(r) for r in fixtures.TEST}
    assert not {id(r['votes']) for r in fixtures.VALIDATION} & {id(r['votes']) for r in fixtures.TEST}
    record('fixture_split_id_and_mutable_object_isolation', validation=len(validation_ids), test=len(test_ids))

    # Perturb the *global* TEST consumed by build_report, and spy on actual selection.
    original_test, original_selector = fixtures.TEST, run_lab.choose_threshold
    observed_selection_inputs = []
    def selector_spy(rows):
        observed_selection_inputs.append(rows is fixtures.VALIDATION)
        return original_selector(rows)
    try:
        fixtures.TEST = deepcopy(original_test)
        for row in fixtures.TEST:
            row.update(gold='never-selected', greedy='G', votes=['V'] * 4)
        run_lab.choose_threshold = selector_spy
        changed = run_lab.build_report()
        assert changed['threshold_selection'] == report['threshold_selection']
        assert changed['validation'] == report['validation']
        assert changed['test']['routed_accuracy'] == 0
        assert observed_selection_inputs == [True]
    finally:
        fixtures.TEST, run_lab.choose_threshold = original_test, original_selector
    record('actual_pipeline_test_perturbation', selected_threshold_unchanged=True,
           selection_received_validation_only=True, changed_test_accuracy=0)

    changed_gold = deepcopy(fixtures.TEST)
    for row in changed_gold:
        row['gold'] = 'different-label'
    routed = m.evaluate_routes(changed_gold,.75)
    for original, changed in zip(report['test']['rows'],routed['rows']):
        assert {k:v for k,v in original.items() if k != 'gold'} == {k:v for k,v in changed.items() if k != 'gold'}
    assert not m.route(list('AAAB'),'C',.75)['fallback']
    assert m.route(list('AAAB'),'C',math.nextafter(.75,1))['fallback']
    assert m.consensus(list('BABA')) == ('A',.5)
    record('routing_gold_independence_and_exact_threshold_boundary', boundary=.75)

    # Exhaustive permutation check of the actual eight authored records.
    expected = dict(A='note-a2', B='note-b2', C='note-c2', D='note-d1')
    for rows in itertools.permutations(fixtures.RECORDS):
        got = m.latest_records(rows,'ABCD')
        assert {k:v['id'] for k,v in got.items()} == expected
    assert report['records']['last_four_records']['D'] is None
    assert report['records']['last_four_records']['B']['id'] == 'note-b1'
    record('all_40320_record_permutations_and_budget_counterexample', permutations=math.factorial(8),
           retained_unit='records, not characters or tokens')

    expected_metrics = dict(
        binary=dict(mean_single_attempt_score=Fraction(5,12),oracle_best_partial_score=Fraction(2,3),
                    mean_single_attempt_full_success=Fraction(5,12),tasks_with_any_full_success=Fraction(2,3)),
        partial=dict(mean_single_attempt_score=Fraction(1,3),oracle_best_partial_score=Fraction(5,8),
                     mean_single_attempt_full_success=Fraction(1,6),tasks_with_any_full_success=Fraction(1,2)))
    for section, metrics in expected_metrics.items():
        for key,value in metrics.items():
            assert math.isclose(report[section][key],float(value),rel_tol=0,abs_tol=1e-15)
    assert report['binary_pass_at_2'] == .5  # Per-task values 1/2, 1, 0; mean 1/2.
    assert report['fields']['all_wrong']['sequence_similarity'] == float(Fraction(11,15))
    record('manual_fraction_metrics', values={s:{k:str(v) for k,v in d.items()} for s,d in expected_metrics.items()},
           binary_pass_at_2='(1/2 + 1 + 0)/3 = 1/2', all_wrong_text_similarity='11/15')

    # Independent exact rational oracle: sequential without-replacement failures.
    count = 0
    for n in range(1,17):
        for c in range(n+1):
            for k in range(1,n+1):
                failure = Fraction(1)
                for i in range(k):
                    failure *= Fraction(max(0,n-c-i),n-i)
                expected_p = float(1-failure)
                assert math.isclose(m.pass_at_k(n,c,k), expected_p, rel_tol=0, abs_tol=1e-15)
                count += 1
    record('pass_at_k_exact_rational_sequential_oracle', cases=count, max_n=16)

    with localcontext() as context:
        context.prec = 80
        for n in (1,10,100,1000,10_000_000):
            exact = 1-(Decimal('0.05').ln()/Decimal(n)).exp()
            assert math.isclose(m.zero_success_upper(n),float(exact),rel_tol=1e-14)
    record('zero_success_80_digit_decimal_oracle', n=[1,10,100,1000,10_000_000])

    # Each independent deep-copied protocol field must appear in the diff.
    left = report['protocol']['left']
    for key in m.PROTOCOL_KEYS:
        right = deepcopy(left)
        right[key] = {'peer_review_changed_field':key}
        assert set(m.protocol_diff(left,right)) == {key}
    assert set(report['protocol']['differences']) == {'tools','aggregation'}
    record('all_11_protocol_fields_detected_with_independent_snapshots', keys=list(m.PROTOCOL_KEYS))

    findings = []
    original_attempts = fixtures.BINARY_ATTEMPTS
    try:
        for repeats in (2,3):
            fixtures.BINARY_ATTEMPTS = deepcopy(original_attempts) * repeats
            changed = run_lab.build_report()
            findings.append(dict(id='F1', condition=f'{3*repeats} tasks made by repeating all three task rows',
                                 expected_binary_pass_at_2=.5, actual_binary_pass_at_2=changed['binary_pass_at_2'],
                                 source='labs/42-gemini-evaluation/run_lab.py:37'))
            assert changed['binary_pass_at_2'] == .5*repeats
            assert math.isclose(changed['binary']['mean_single_attempt_score'],5/12)
    finally:
        fixtures.BINARY_ATTEMPTS = original_attempts

    protocols = run_lab.build_report()['protocol']
    aliased = protocols['left']['budget'] is protocols['right']['budget']
    protocols['right']['budget']['steps'] = 1000
    recomputed = m.protocol_diff(protocols['left'],protocols['right'])
    assert aliased and protocols['left']['budget']['steps'] == 1000 and 'budget' not in recomputed
    findings.append(dict(id='F2', condition='Modify only returned right.budget.steps from 500 to 1000',
                         shared_budget_object=aliased, left_steps=protocols['left']['budget']['steps'],
                         right_steps=protocols['right']['budget']['steps'], budget_diff_present=False,
                         source='labs/42-gemini-evaluation/run_lab.py:24'))

    # Low-priority boundaries: actual fixture results are unaffected.
    type_boundary = m.field_scores({'A':1},{'A':True})
    numeric_boundary = m.pass_at_k(10**17,1,1)
    assert type_boundary['exact_schema_and_values'] is True
    assert numeric_boundary == 0.0
    boundaries = dict(
        field_type_equality=dict(input='gold A=1; predicted A=true', result=type_boundary,
                                 condition='Python value equality; not a typed JSON Schema validator'),
        large_n_cancellation=dict(n=10**17,c=1,k=1,expected=1e-17,actual=numeric_boundary,
                                  condition='Far beyond the authored small-example range; 1-p subtraction loses precision'),
        protocol_hashes=dict(condition='The mock protocol hashes literal labels, not an actual dataset or prompt file',
                             source='labs/42-gemini-evaluation/run_lab.py:19-20'))
    after = source_hashes()
    assert before == after
    return dict(kind='independent_read_only_peer_review', python=platform.python_version(),
                scope='Lab42 files plus design document; no Gemini report or future tutorial text reread in this review',
                source_sha256=before, source_unchanged=True, passed_checks=observations,
                actionable_findings=findings, additional_boundaries=boundaries)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    dest = args.output.resolve()
    allowed_parent = (ROOT/'research/reading').resolve()
    if dest.parent != allowed_parent or not dest.name.startswith('gemini-lab-peer-review'):
        parser.error('Output must use research/reading/gemini-lab-peer-review*')
    output = review()
    with dest.open('x',encoding='utf-8') as stream:
        json.dump(output,stream,ensure_ascii=False,indent=2,allow_nan=False)
        stream.write('\n')
    print(f'Saved {dest}; {len(output["passed_checks"])} independent checks; F1/F2 reproduced.')
