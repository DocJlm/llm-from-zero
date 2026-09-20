"""Small behavior checks and independent enumerations, not model benchmarks."""
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

from mimo_evidence import (build_report, grouped_reward, kv_cache_bytes,
                           parallel_mtp_positions, parameter_counts, pass_at_k,
                           relative_advantages)

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "architecture.json").read_text(encoding="utf-8"))
WEIGHTS = [Fraction(1, 5), Fraction(3, 10), Fraction(1, 2)]


class EvidenceChecks(unittest.TestCase):
    def test_pass_k_matches_every_small_subset(self):
        for n in range(1, 9):
            for correct in range(n + 1):
                answers = [True] * correct + [False] * (n - correct)
                for k in range(1, n + 1):
                    subsets = list(itertools.combinations(answers, k))
                    observed = Fraction(sum(any(s) for s in subsets), len(subsets))
                    self.assertEqual(pass_at_k(n, correct, k), observed)

    def test_pass_one_equals_mean(self):
        self.assertEqual(pass_at_k(32, 8, 1), Fraction(1, 4))
        self.assertEqual(pass_at_k(32, 8, 32), 1)

    def test_pass_k_requires_enough_candidates(self):
        for args in [(0, 0, 1), (3, 4, 1), (3, 2, 4), (3, 2, 0), (True, 0, 1), (3, -1, 1)]:
            with self.assertRaises(ValueError):
                pass_at_k(*args)

    def test_all_reward_patterns(self):
        for outcomes in itertools.product((False, True), repeat=6):
            groups = [outcomes[:2], outcomes[2:4], outcomes[4:]]
            # Independent fixed six-test scoring table; no call to group helper.
            soft = sum((Fraction(score) * passed for score, passed in zip(
                [Fraction(1, 10)] * 2 + [Fraction(3, 20)] * 2 + [Fraction(1, 4)] * 2, outcomes)), Fraction(0))
            strict = (Fraction(1, 5) * all(outcomes[:2])
                      + Fraction(3, 10) * all(outcomes[:4])
                      + Fraction(1, 2) * all(outcomes))
            self.assertEqual(grouped_reward(groups, WEIGHTS, strict=False), soft)
            self.assertEqual(grouped_reward(groups, WEIGHTS, strict=True), strict)
            self.assertLessEqual(strict, soft)

    def test_harder_tests_do_not_bypass_strict_easy_group(self):
        groups = [[True, False], [True, True], [True, True]]
        self.assertEqual(grouped_reward(groups, WEIGHTS, strict=True), 0)
        self.assertEqual(grouped_reward(groups, WEIGHTS, strict=False), Fraction(9, 10))

    def test_reward_rejects_empty_or_non_boolean_tests(self):
        for groups, weights in [([], []), ([[]], [Fraction(1)]), ([[1]], [Fraction(1)]),
                                ([[True]], [Fraction(2)]), ([[True]], [1.0]),
                                ([[True]], [Fraction(0)])]:
            with self.assertRaises(ValueError):
                grouped_reward(groups, weights, strict=True)

    def test_constant_reward_is_explicitly_filtered(self):
        for value in (0.0, 0.5, 1.0):
            result = relative_advantages([value] * 4)
            self.assertTrue(result["filtered"])
            self.assertEqual(result["advantages"], [0.0] * 4)

    def test_advantage_mean_variance_and_affine_invariance(self):
        a = relative_advantages([0.0, 0.25, 0.75, 1.0])["advantages"]
        b = relative_advantages([4.0, 4.5, 5.5, 6.0])["advantages"]
        self.assertAlmostEqual(math.fsum(a), 0)
        self.assertAlmostEqual(math.fsum(x * x for x in a) / len(a), 1)
        for x, y in zip(a, b):
            self.assertAlmostEqual(x, y)

    def test_advantage_rejects_nonfinite(self):
        for rewards in [[1.0], [0.0, float("nan")], [1.0, float("inf")]]:
            with self.assertRaises(ValueError):
                relative_advantages(rewards)

    def test_parallel_mtp_positions(self):
        tokens = list(range(101, 108))
        rows = parallel_mtp_positions(tokens, 2)
        self.assertEqual([r["main_input_token"] for r in rows], [101, 102, 103, 104])
        self.assertEqual([r["teacher_token"] for r in rows], [103, 104, 105, 106])
        self.assertEqual([r["target_token"] for r in rows], [104, 105, 106, 107])
        self.assertEqual([len(parallel_mtp_positions(tokens, d)) for d in (1, 2, 3)], [5, 4, 3])
        self.assertEqual(tokens, list(range(101, 108)))

    def test_parallel_mtp_rejects_missing_target(self):
        for tokens, depth in [([1, 2], 1), ([1, 2, 3], 2), ([1, 2, 3], 0)]:
            with self.assertRaises(ValueError):
                parallel_mtp_positions(tokens, depth)

    def test_parameter_count_matches_published_index_size(self):
        result = parameter_counts(CONFIG)
        self.assertEqual(result["main"], 7_622_619_136)
        self.assertEqual(result["mtp_each"], 210_790_400)
        self.assertEqual(result["with_mtp"] * 2, CONFIG["index_total_size"])

    def test_other_layout_is_not_silently_counted(self):
        for changes in [{"tie_embeddings": True}, {"qkv_bias": False},
                        {"query_heads": 31}, {"kv_heads": 7}]:
            with self.assertRaises(ValueError):
                parameter_counts(CONFIG | changes)

    def test_cache_length_batch_and_kv_heads(self):
        args = {"layers": 36, "kv_heads": 8, "head_dim": 128, "tokens": 32768}
        baseline = kv_cache_bytes(**args)
        self.assertEqual(baseline, 9 * 2**29)
        self.assertEqual(kv_cache_bytes(**(args | {"batch": 4})), 4 * baseline)
        self.assertEqual(kv_cache_bytes(**(args | {"kv_heads": 32})), 4 * baseline)
        self.assertEqual(kv_cache_bytes(**(args | {"tokens": 49152})), 3 * baseline // 2)
        with self.assertRaises(ValueError):
            kv_cache_bytes(**(args | {"tokens": 0}))

    def test_report_labels_and_arithmetic(self):
        report = build_report(CONFIG)
        self.assertEqual(report["evaluation"]["macro_average"]["pass@1"]["exact"], "7/16")
        self.assertEqual(report["evaluation"]["macro_average"]["pass@2"]["exact"], "7/12")
        self.assertEqual(report["evaluation"]["macro_average"]["pass@4"]["exact"], "3/4")
        self.assertIn("not_mimo_training", report["kind"])
        self.assertTrue(report["resource_estimates"]["not_a_device_fit_guarantee"])

    def test_cli_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "new-output"
            command = [sys.executable, "-X", "utf8", str(HERE / "mimo_evidence.py"), "--out", str(output)]
            first = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(first.returncode, 0, first.stderr)
            before = (output / "report.json").read_bytes()
            second = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual(before, (output / "report.json").read_bytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)
