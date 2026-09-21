"""Targeted checks for the measurement distinctions this lab teaches."""
import copy
from contextlib import redirect_stderr
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import run_lab

from scoring import (check_integer_list, exact_integer_list, grade_code, lcs,
                     normalize, overlap, score_text)

FIXTURE = json.loads(Path(__file__).with_name('fixtures.json').read_text(encoding='utf-8'))


class ScoringTests(unittest.TestCase):
    def test_normalization_is_selected_by_task(self):
        self.assertNotEqual(normalize(' 北京 ', 'identity'), '北京')
        self.assertEqual(normalize(' 北京 ', 'strip'), '北京')
        self.assertEqual(normalize('cafe\u0301', 'NFC'), 'café')
        self.assertEqual(normalize('x²', 'NFC'), 'x²')  # NFC must not silently become NFKC.
        self.assertEqual(normalize('-3', 'strip'), '-3')
        with self.assertRaises(ValueError):
            normalize('北京', 'remove_everything')

    def test_overlap_counts_multiplicity_and_empty_convention(self):
        result = overlap(['学', '学', '习'], ['学', '习'])
        self.assertEqual(result['matched'], 2)
        self.assertEqual(result['precision']['numerator'], 2)
        self.assertEqual(result['precision']['denominator'], 3)
        self.assertEqual(result['f1']['value'], 0.8)
        empty = overlap([], ['北京'])
        self.assertEqual(empty['precision']['value'], 0)
        self.assertEqual(empty['f1']['value'], 0)
        with self.assertRaises(ValueError):
            overlap([], [])

    def test_lcs_preserves_order_and_returns_a_valid_alignment(self):
        p, r = ['先', '训练', '再', '测试'], ['先', '测试', '再', '训练']
        result = lcs(p, r)
        self.assertEqual(result['length'], 2)
        self.assertEqual(result['f1']['value'], 0.5)
        pairs = result['pairs']
        self.assertEqual(len(pairs), 2)
        for pair in pairs:
            self.assertEqual(p[pair['prediction_index']], r[pair['reference_index']])
            self.assertEqual(pair['token'], p[pair['prediction_index']])
        self.assertTrue(all(a['prediction_index'] < b['prediction_index']
                            and a['reference_index'] < b['reference_index']
                            for a, b in zip(pairs, pairs[1:])))

    def test_best_reference_is_a_whole_reference(self):
        record = copy.deepcopy(FIXTURE['text_records'][5])
        result = score_text(record)
        self.assertEqual(len(result['per_reference']), 2)
        self.assertEqual(result['max_by_metric']['overlap_f1']['reference_id'], 'full-city')
        self.assertEqual(result['max_by_metric']['normalized_exact']['score']['value'], 1)
        # No full reference equals the prediction; pooling their pieces would invent a perfect score.
        record.update(raw='北京上海', tokens=['北京', '上海'])
        record['references'] = [{'id': 'a', 'raw': '北京', 'tokens': ['北京']},
                                {'id': 'b', 'raw': '上海', 'tokens': ['上海']}]
        result = score_text(record)
        self.assertEqual(result['max_by_metric']['overlap_f1']['score']['numerator'], 2)
        self.assertEqual(result['max_by_metric']['overlap_f1']['score']['denominator'], 3)
        self.assertEqual(result['max_by_metric']['overlap_f1']['reference_id'], 'a')

    def test_missing_is_not_a_completed_empty_answer(self):
        empty = score_text(FIXTURE['text_records'][6])
        missing = score_text(FIXTURE['text_records'][7])
        self.assertEqual(empty['state'], 'completed')
        self.assertEqual(empty['max_by_metric']['overlap_f1']['score']['value'], 0)
        self.assertIsNone(missing['max_by_metric'])
        self.assertIsNone(missing['raw'])

    def test_tokens_must_match_the_declared_normalization(self):
        record = copy.deepcopy(FIXTURE['text_records'][0])
        record['normalization'] = 'identity'  # Supplied pieces no longer cover the raw spaces.
        with self.assertRaises(ValueError):
            score_text(record)
        record = copy.deepcopy(FIXTURE['text_records'][0])
        record['raw'] = 'x' * 257
        with self.assertRaises(ValueError):
            score_text(record)

    def test_code_contract_distinguishes_zero_order_and_duplicates(self):
        test = FIXTURE['code_task']['tests'][3]
        before = copy.deepcopy(test)
        for name in ('comprehension', 'append_loop'):
            self.assertEqual(grade_code(name, test)['status'], 'passed')
        positive = grade_code('positive_only_bug', test)
        unique = grade_code('sorted_unique_bug', test)
        self.assertEqual(positive['actual'], [2, 2])
        self.assertEqual(unique['actual'], [0, 2])
        self.assertEqual(positive['status'], 'failed_contract')
        self.assertEqual(unique['status'], 'failed_contract')
        self.assertEqual(test, before)
        self.assertFalse(exact_integer_list([True], [1]))
        with self.assertRaises(ValueError):
            check_integer_list([True])
        with self.assertRaises(ValueError):
            grade_code('external_module', test)

    def test_existing_output_is_rejected_before_scoring(self):
        existing = Path(__file__).with_name('fixtures.json')
        before = existing.read_bytes()
        with patch('sys.argv', ['run_lab.py', '--out', str(existing)]), \
                patch.object(run_lab, 'run_fixture') as execute, redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as stopped:
                run_lab.main()
        self.assertEqual(stopped.exception.code, 2)
        execute.assert_not_called()
        self.assertEqual(existing.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
