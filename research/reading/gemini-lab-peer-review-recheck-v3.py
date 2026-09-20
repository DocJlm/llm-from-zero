"""Targeted post-fix review. Keep the original peer-review evidence unchanged."""
import argparse
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT/'labs/42-gemini-evaluation'
sys.path.insert(0,str(LAB))
import fixtures
import mechanisms
import run_lab


def hashes():
    return {p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest()
            for p in sorted(LAB.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}


def subset_success(row,k=2):
    # Exact sequential without-replacement failure probability, not math.comb.
    failure = Fraction(1)
    n, c = len(row),sum(row)
    for i in range(k):
        failure *= Fraction(max(0,n-c-i),n-i)
    return 1-failure


def check():
    before = hashes()
    suite = subprocess.run([sys.executable,'-B','-X','utf8',str(LAB/'checks.py')],cwd=ROOT,
                           env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),
                           capture_output=True,text=True,encoding='utf-8')
    assert suite.returncode == 0, suite.stdout + suite.stderr
    old_reference = LAB/'results/reference.json'
    assert sha256(old_reference.read_bytes()).hexdigest() == '6dc764112a806d5f4447e1c08d84959791141edf3c64c315cd3ed154183690df'
    reference_v2 = json.loads((LAB/'results/reference-v3.json').read_text(encoding='utf-8'))
    report = run_lab.build_report()
    assert report == reference_v2
    assert report['inputs']['run_lab.py'] == sha256((LAB/'run_lab.py').read_bytes()).hexdigest()
    protocol = report['protocol']
    serialized = json.dumps(protocol['dataset'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')
    for side in ('left','right'):
        assert protocol[side]['dataset_sha256'] == sha256(serialized).hexdigest()
        assert protocol[side]['prompt_sha256'] == sha256(protocol['prompt'].encode('utf-8')).hexdigest()
    scalar_cases = 0
    for gold in (True,1,1.0,'1'):
        for predicted in (True,1,1.0,'1'):
            expected = type(gold) is type(predicted)
            scored = mechanisms.field_scores({'A':gold},{'A':predicted})
            assert scored['exact_schema_and_values'] is expected
            assert scored['field_accuracy'] == float(expected)
            scalar_cases += 1
    for invalid in ({'nested':1},[],None,float('nan'),float('inf')):
        try:
            mechanisms.field_scores({'A':1},{'A':invalid})
        except ValueError:
            pass
        else:
            raise AssertionError('invalid non-flat or non-finite scalar accepted')
    probability_cases = 0
    for n in range(1,17):
        for c in range(n+1):
            for k in range(1,n+1):
                expected = subset_success([1]*c+[0]*(n-c),k)
                assert math.isclose(mechanisms.pass_at_k(n,c,k),float(expected),rel_tol=0,abs_tol=1e-15)
                probability_cases += 1
    for n in (10**17,10**20,10**100):
        assert math.isclose(mechanisms.pass_at_k(n,1,1),1/n,rel_tol=1e-14)
    try:
        near_one = dict(result=mechanisms.pass_at_k(10**17,10**17-1,1))
    except ValueError as exc:
        near_one = dict(error=type(exc).__name__,message=str(exc))

    assert near_one == dict(result=1.0)
    assert sha256((LAB/'results/reference-v2.json').read_bytes()).hexdigest() == '6b63d66d9f6596cf043ee284247e23fad6c6460fee315497507b9b7eeb0e5f28'
    scenarios = []
    original = fixtures.BINARY_ATTEMPTS
    try:
        cases = [
            ('one_sparse_task',[[1,0,0,0]]),
            ('one_always_success',[[1,1,1,1]]),
            ('one_always_failure',[[0,0,0,0]]),
            ('all_tasks_duplicated',deepcopy(original)*2),
            ('all_tasks_triplicated',deepcopy(original)*3),
            ('five_different_tasks',deepcopy(original)+[[0,0,1,1],[0,1,1,1]]),
        ]
        for name,rows in cases:
            fixtures.BINARY_ATTEMPTS = rows
            result = run_lab.build_report()
            expected = sum(map(subset_success,rows),Fraction(0))/len(rows)
            got = result['binary_pass_at_2']
            assert math.isclose(got,float(expected),rel_tol=0,abs_tol=1e-15)
            assert result['binary']['tasks'] == len(rows)
            assert 0 <= got <= 1
            scenarios.append(dict(name=name,tasks=len(rows),expected=str(expected),actual=got))
    finally:
        fixtures.BINARY_ATTEMPTS = original

    protocols = run_lab.build_report()['protocol']
    left, right = protocols['left'], protocols['right']
    original_left = deepcopy(left)
    assert left is not right and left['budget'] is not right['budget']
    right['budget']['steps'] = 1000
    assert left == original_left
    diff = mechanisms.protocol_diff(left,right)
    assert diff['budget'] == {'left':{'steps':500,'screen':'1080p'},'right':{'steps':1000,'screen':'1080p'}}
    assert set(diff) == {'tools','budget','aggregation'}
    right['tools'].append('peer-tool')
    assert left == original_left

    original_test = fixtures.TEST
    try:
        fixtures.TEST = deepcopy(original_test)
        for row in fixtures.TEST:
            row.update(gold='different-gold',votes=['candidate']*4,greedy='greedy')
        modified = run_lab.build_report()
        assert modified['threshold_selection'] == report['threshold_selection']
        assert modified['validation'] == report['validation']
        assert modified['test']['routed_accuracy'] == 0
    finally:
        fixtures.TEST = original_test

    assert before == hashes()
    return dict(kind='independent_post_fix_peer_review',python=platform.python_version(),
                source_sha256=before,source_unchanged=True,
                suite=dict(returncode=suite.returncode,stdout=suite.stdout,stderr=suite.stderr),
                old_reference_unchanged=True,new_reference_reproduced=True,run_lab_hash_recorded=True,
                protocol_dataset_and_prompt_hash_recomputed=True,
                scalar_type_comparisons=scalar_cases,nonflat_and_nonfinite_rejected=True,
                pass_at_k_rational_cases=probability_cases,tiny_probability_checks_passed=True,
                near_one_extreme_boundary=dict(n=10**17,c=10**17-1,k=1,expected_float=1.0,actual=near_one),
                F1=dict(status='resolved',scenarios=scenarios),
                F2=dict(status='resolved',left_unmodified=True,budget_diff=diff['budget']),
                actual_pipeline_test_perturbation_passed=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    dest = args.output.resolve()
    if dest.parent != (ROOT/'research/reading').resolve() or not dest.name.startswith('gemini-lab-peer-review'):
        parser.error('Output must use research/reading/gemini-lab-peer-review*')
    result = check()
    with dest.open('x',encoding='utf-8') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False)
        stream.write('\n')
    print(f'Saved {dest}; F1 and F2 resolved; all targeted checks passed.')
