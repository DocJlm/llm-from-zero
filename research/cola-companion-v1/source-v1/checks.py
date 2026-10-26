"""Independent finite enumeration and contract regressions, no neural test doubles."""
import copy
import itertools
import json
from pathlib import Path
import unittest
from core import distribution, probability, score, stream_key, trajectory, visibility
from run import default_fixture
from verify_saved import flow_oracle, mask_oracle, probability_oracle, same, score_oracle

COUNTS = {'distributions': 0, 'trajectories': 0, 'visibility_conditions': 0,
          'visibility_cells': 0, 'bad_parameters': 0, 'scoring_conditions': 0}


class Checks(unittest.TestCase):
    def test_all_probability_combinations(self):
        for values in itertools.product(['1/10', '1/4', '1/2', '3/4', '9/10'], repeat=4):
            result = distribution(*values)
            same(result, probability_oracle(result))
            self.assertLessEqual(result['elbo'], result['log_probability']+1e-12)
            COUNTS['distributions'] += 1
        result = distribution('1/2', '3/4', '1/4', '3/4')
        self.assertAlmostEqual(result['posterior_kl'], 0)

    def test_block_budget_eos_and_patch(self):
        for b, patch, p, n, steps, eos in itertools.product([1, 2, 4], [1, 2], range(13),
                                                            [0, 1, 2, 5, 8], [1, 3], [None, 0, 3]):
            if p % patch:
                continue
            result = trajectory(p, n, b, patch, steps, eos)
            same(result, flow_oracle(result['config']))
            self.assertLessEqual(len(result['returned']), n)
            if 'EOS' in result['returned']:
                self.assertEqual(result['returned'][-1], 'EOS')
            COUNTS['trajectories'] += 1

    def test_visibility_independent_sets(self):
        for b, n, m in itertools.product(range(1, 6), range(1, 6), range(1, 6)):
            result = visibility([n, m], b)
            same(result, mask_oracle([n, m], b))
            COUNTS['visibility_conditions'] += 1
            COUNTS['visibility_cells'] += (2*(n+m))**2

    def test_reject_invalid_parameters(self):
        for text in ['nan', 'inf', '-1/2', '0', '1', '1/0', '1/10000000000', '1e99999999', True]:
            with self.assertRaises(ValueError):
                probability(text, True)
            COUNTS['bad_parameters'] += 1
        for kwargs in [{'prefix': 3, 'patch': 2}, {'budget': -1}, {'block': 0}, {'steps': 0},
                       {'patch': 0}, {'prefix': 129}, {'eos_index': -1}, {'steps': True},
                       {'sample_id': ''}, {'seed': -1}]:
            base = dict(prefix=0, budget=2, block=4, patch=1, steps=3)
            base.update(kwargs)
            with self.assertRaises(ValueError):
                trajectory(**base)
            COUNTS['bad_parameters'] += 1

    def test_scoring_bad_rows_and_missing_tasks(self):
        truth, prediction = default_fixture()
        perfect = truth
        half = '\n'.join(x for x in truth.splitlines() if 'alpha' in x)+'\n'
        weird = '\n'.join(['null', '[]', '{}', '"A"', '{"task":false,"id":"0","answer":"A"}',
                          '{"task":"alpha","id":"0","answer":["A"]}',
                          '{"task":"beta","id":"0","answer":NaN}'])+'\n'
        for text in [prediction, perfect, half, '', '\n', truth+truth, weird, prediction[::-1]]:
            same(score(truth, text), score_oracle(truth, text))
            COUNTS['scoring_conditions'] += 1
        result = score(truth, prediction)
        self.assertEqual((result['expected'], result['valid'], result['correct']), (8, 4, 3))
        self.assertEqual(result['macro_accuracy_full'], .375)
        self.assertEqual(result['conditional_accuracy_valid'], .75)
        self.assertFalse(result['complete'])
        self.assertEqual(score(truth, half)['macro_accuracy_full'], .5)
        self.assertEqual(score(truth, half)['macro_accuracy_covered_tasks'], 1)
        for invalid_truth in ['', truth+truth, truth.replace('"A"', '""', 1)]:
            with self.assertRaises(ValueError):
                score(invalid_truth, prediction)

    def test_tuple_identity_and_order(self):
        # The source additive scheme collides here; tuple serialization does not.
        self.assertNotEqual(stream_key(11, '10000', 0), stream_key(11, '0', 1))
        self.assertNotEqual(stream_key(11, 'a,1', 2), stream_key(11, 'a', 12))
        ids = ['甲', 'sample-0', 'sample-1']
        first = {i: trajectory(3, 5, 4, 1, 3, sample_id=i) for i in ids}
        second = {i: trajectory(3, 5, 4, 1, 3, sample_id=i) for i in reversed(ids)}
        self.assertEqual(first, second)

    def test_semantic_oracles_reject_changed_results(self):
        p = distribution('1/2', '3/4', '1/4', '1/2')
        p['elbo'] += .2
        with self.assertRaises(AssertionError):
            same(p, probability_oracle(p))
        flow = trajectory(3, 5, 4, 1, 3)
        corrupt = copy.deepcopy(flow)
        corrupt['events'][1]['branch'] = 'unconditioned'
        with self.assertRaises(AssertionError):
            same(corrupt, flow_oracle(flow['config']))


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks))
    print(json.dumps({'passed': result.wasSuccessful(), **COUNTS}))
    raise SystemExit(not result.wasSuccessful())
