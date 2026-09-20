"""Independent small oracles and behavior checks; standard library only."""
import itertools
import math
import unittest
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import fixtures
from mechanisms import *
from run_lab import build_report


class Checks(unittest.TestCase):
    def test_latest_is_revision_not_last_position(self):
        result=latest_records(fixtures.RECORDS,['A','B','C','D','missing'])
        self.assertEqual([result[k]['id'] for k in 'ABCD'],['note-a2','note-b2','note-c2','note-d1'])
        self.assertIsNone(result['missing'])
        self.assertEqual(result,latest_records(list(reversed(fixtures.RECORDS)),list(result)))

    def test_small_permutation_oracle(self):
        rows=fixtures.RECORDS[:3]+[fixtures.RECORDS[4]]
        for perm in itertools.permutations(rows):
            self.assertEqual(latest_records(perm,['B'])['B']['id'],'note-b2')

    def test_duplicate_and_conflict(self):
        with self.assertRaisesRegex(ValueError,'duplicate record'):
            latest_records(fixtures.RECORDS+[fixtures.RECORDS[0]],['A'])
        bad=dict(fixtures.RECORDS[0],id='conflict',text='不同内容')
        with self.assertRaisesRegex(ValueError,'conflicting'):
            latest_records(fixtures.RECORDS+[bad],['A'])

    def test_same_revision_tie(self):
        a=fixtures.RECORDS[0];b=dict(a,id='aaa')
        self.assertEqual(latest_records([a,b],['A']),latest_records([b,a],['A']))

    def test_input_schema(self):
        for replacement in [dict(revision=True),dict(revision=0),dict(text='')]:
            with self.assertRaises(ValueError):
                latest_records([dict(fixtures.RECORDS[0],**replacement)],['A'])
        with self.assertRaises(ValueError):latest_records([{}],['A'])

    def test_similar_text_all_fields_wrong(self):
        r=field_scores(dict(A=1,B=2,C=3,D=4),dict(A=9,B=9,C=9,D=9))
        self.assertEqual(r['field_accuracy'],0)
        # Eleven matching non-digit characters out of fifteen in both strings.
        self.assertAlmostEqual(r['sequence_similarity'],22/30)
        self.assertFalse(r['exact_schema_and_values'])

    def test_extra_and_missing_fields(self):
        r=field_scores(dict(A=1,B=2),dict(A=1,B=2,C=3))
        self.assertEqual(r['field_accuracy'],1)
        self.assertFalse(r['exact_schema_and_values'])
        self.assertEqual(field_scores(dict(A=1,B=2),dict(A=1))['field_accuracy'],.5)

    def test_field_types_are_part_of_contract(self):
        for wrong in (True,1.0,'1'):
            r=field_scores(dict(A=1),dict(A=wrong))
            self.assertEqual(r['field_accuracy'],0)
            self.assertFalse(r['exact_schema_and_values'])

    def test_validation_selection_and_generalization(self):
        s=choose_threshold(fixtures.VALIDATION)
        self.assertEqual(s['threshold'],.75)
        self.assertEqual(evaluate_routes(fixtures.VALIDATION,.75)['routed_accuracy'],7/8)
        self.assertEqual(evaluate_routes(fixtures.TEST,.75)['routed_accuracy'],2/4)
        with self.assertRaises(ValueError):choose_threshold(fixtures.TEST)

    def test_no_test_labels_in_threshold_selection(self):
        before=choose_threshold(fixtures.VALIDATION)
        changed=deepcopy(fixtures.TEST)
        for r in changed:r['gold']='impossible'
        evaluate_routes(changed,before['threshold'])
        self.assertEqual(before,choose_threshold(fixtures.VALIDATION))

    def test_consensus_is_not_truth(self):
        self.assertEqual(route(['C']*4,'B',.75)['answer'],'C')
        self.assertEqual(consensus(['B','A','B','A']),('A',.5))
        self.assertFalse(route(['A','A','A','B'],'C',.75)['fallback'])

    def test_routing_counts_all_generated_candidates(self):
        r=evaluate_routes(fixtures.VALIDATION,.75)
        self.assertEqual(r['candidate_calls'],32)
        self.assertEqual(r['extra_greedy_calls'],3)

    def test_attempt_denominators(self):
        r=summarize_attempts(fixtures.BINARY_ATTEMPTS)
        self.assertEqual(r['total_attempts'],12)
        self.assertAlmostEqual(r['mean_single_attempt_score'],5/12)
        self.assertEqual(r['tasks_with_any_full_success'],2/3)

    def test_partial_is_not_full_success(self):
        r=summarize_attempts(fixtures.PARTIAL_ATTEMPTS)
        self.assertAlmostEqual(r['mean_single_attempt_score'],1/3)
        self.assertEqual(r['oracle_best_partial_score'],.625)
        self.assertEqual(r['tasks_with_any_full_success'],.5)
        self.assertAlmostEqual(r['mean_single_attempt_full_success'],1/6)

    def test_pass_at_k_all_small_combinations(self):
        for n in range(1,9):
            for c in range(n+1):
                values=[1]*c+[0]*(n-c)
                for k in range(1,n+1):
                    combinations=list(itertools.combinations(values,k))
                    exact=sum(any(x) for x in combinations)/len(combinations)
                    self.assertAlmostEqual(pass_at_k(n,c,k),exact)

    def test_small_probability_does_not_cancel(self):
        self.assertTrue(math.isclose(pass_at_k(10**20,1,1),1e-20,rel_tol=1e-14))
        self.assertEqual(pass_at_k(10**17,10**17-1,1),1.0)

    def test_report_uses_actual_task_count(self):
        original=fixtures.BINARY_ATTEMPTS
        try:
            for copies in (1,2,3):
                fixtures.BINARY_ATTEMPTS=original*copies
                self.assertAlmostEqual(build_report()['binary_pass_at_2'],.5)
        finally:fixtures.BINARY_ATTEMPTS=original

    def test_zero_success_bound(self):
        for n in (1,10,100,1000):
            p=zero_success_upper(n)
            self.assertAlmostEqual((1-p)**n,.05)
        self.assertGreater(zero_success_upper(10),zero_success_upper(100))

    def test_invalid_metric_inputs(self):
        for m in ([],[[]],[[1],[0,1]],[[float('nan')]],[[2]]):
            with self.assertRaises(ValueError):summarize_attempts(m)
        for args in [(0,0,1),(2,3,1),(2,1,3),(True,0,1)]:
            with self.assertRaises(ValueError):pass_at_k(*args)
        with self.assertRaises(ValueError):zero_success_upper(0)
        with self.assertRaises(ValueError):route([], 'A',.75)

    def test_protocol_diff_and_missing_contract(self):
        r=build_report()['protocol']
        self.assertEqual(set(r['differences']),{'tools','aggregation'})
        self.assertEqual(protocol_diff(r['left'],r['left']),{})
        with self.assertRaises(ValueError):protocol_diff({},r['right'])

    def test_protocol_budget_independence(self):
        r=build_report()['protocol']
        r['right']['budget']['steps']=100
        self.assertEqual(r['left']['budget']['steps'],500)
        self.assertIn('budget',protocol_diff(r['left'],r['right']))

    def test_cli_foreign_cwd_and_overwrite_refusal(self):
        with tempfile.TemporaryDirectory() as temp:
            dest=Path(temp)/'run.json'
            cmd=[sys.executable,'-X','utf8',str(Path(__file__).with_name('run_lab.py').resolve()),'--output',str(dest)]
            first=subprocess.run(cmd,cwd=temp,capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(first.returncode,0,first.stderr)
            original=dest.read_bytes()
            data=json.loads(original)
            self.assertEqual(data['test']['routed_accuracy'],.5)
            second=subprocess.run(cmd,cwd=temp,capture_output=True,text=True,encoding='utf-8')
            self.assertNotEqual(second.returncode,0)
            self.assertEqual(original,dest.read_bytes())


if __name__=='__main__':unittest.main(verbosity=2)
