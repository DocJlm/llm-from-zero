"""Independent closed forms and information-flow properties, not snapshots."""
import math
import unittest

from attention import (IDENTITY, VALUE_PROJECTION, X, attend, bigram_distribution,
                       build_report, example, future_derivative, matmul, mix_future,
                       nll, rnn_states, self_attention, softmax)


class AttentionChecks(unittest.TestCase):
    def assertMatrixClose(self, actual, expected):
        self.assertEqual(len(actual), len(expected))
        for a, b in zip(actual, expected):
            self.assertEqual(len(a), len(b))
            for left, right in zip(a, b):
                self.assertAlmostEqual(left, right, places=11)

    def test_single_visible_value(self):
        self.assertEqual(example(X)["output"][0], [2.0, 0.0])

    def test_two_key_closed_form(self):
        # Ratio exp(score1-score0) gives a two-outcome logistic probability.
        a = 1 / (1 + math.exp(1 / math.sqrt(2)))
        self.assertMatrixClose([example(X)["output"][1]], [[2 * a, 4 * (1 - a)]])

    def test_three_key_closed_form(self):
        ratio = math.exp(1 / math.sqrt(2))
        a, c = 1 / (2 + ratio), ratio / (2 + ratio)
        self.assertMatrixClose([example(X)["output"][2]], [[2 * (a + c), 4 * (a + c)]])

    def test_distribution_and_exact_forbidden_zero(self):
        for i, row in enumerate(example(X)["weights"]):
            self.assertAlmostEqual(sum(row), 1)
            self.assertTrue(all(value >= 0 for value in row))
            self.assertTrue(all(value == 0 for value in row[i + 1:]))

    def test_constant_values_preserved(self):
        actual = attend(X, X, [[-2, 7, 1]] * 3)["output"]
        self.assertMatrixClose(actual, [[-2, 7, 1]] * 3)

    def test_output_convex_bounds(self):
        for row in example(X)["output"]:
            self.assertTrue(0 <= row[0] <= 2)
            self.assertTrue(0 <= row[1] <= 4)

    def test_prefix_equals_full_causal_prefix(self):
        for length in [1, 2, 3]:
            self.assertMatrixClose(example(X[:length])["output"], example(X)["output"][:length])

    def test_future_change_invisible(self):
        changed = [X[0], X[1], [10, -5]]
        self.assertMatrixClose(example(X)["output"][:2], example(changed)["output"][:2])
        self.assertNotEqual(example(X, causal=False)["output"][0], example(changed, causal=False)["output"][0])

    def test_future_derivative(self):
        self.assertEqual(future_derivative(causal=True), 0.0)
        self.assertGreater(abs(future_derivative(causal=False)), 0.1)

    def test_mask_cannot_repair_already_leaked_input(self):
        changed = [X[0], X[1], [10, -5]]
        self.assertNotEqual(example(mix_future(X))["output"][1], example(mix_future(changed))["output"][1])

    def test_score_zero_is_not_mask(self):
        weights = softmax([1 / math.sqrt(2), 0, 0])
        self.assertGreater(weights[1], 0)
        self.assertGreater(weights[2], 0)

    def test_post_softmax_mask_needs_renormalization(self):
        unmasked = example(X, causal=False)["weights"][0]
        kept = [unmasked[0], 0, 0]
        self.assertLess(sum(kept), 1)
        self.assertEqual([x / sum(kept) for x in kept], [1, 0, 0])

    def test_no_position_last_row_prefix_permutation(self):
        self.assertMatrixClose([example([X[1], X[0], X[2]])["output"][-1]], [example(X)["output"][-1]])
        self.assertNotEqual(example([X[1], X[0], X[2]])["output"][0], example(X)["output"][0])

    def test_different_key_value_widths(self):
        result = self_attention(X, [[1], [2]], [[2], [1]], [[1, 0, 2], [0, 1, 3]])
        self.assertEqual(len(result["q"][0]), 1)
        self.assertEqual(len(result["output"][0]), 3)

    def test_stable_softmax_and_shift_invariance(self):
        self.assertEqual(softmax([10000, 10000, -math.inf]), [0.5, 0.5, 0])
        self.assertMatrixClose([softmax([1, 2, 3])], [softmax([101, 102, 103])])

    def test_invalid_scores_raise(self):
        for invalid in [[], [-math.inf], [math.inf, 0], [math.nan, 0]]:
            with self.assertRaises(ValueError):
                softmax(invalid)

    def test_shape_errors_raise(self):
        with self.assertRaises(ValueError):
            matmul([[1, 2]], [[1, 2]])
        with self.assertRaises(ValueError):
            attend([[1]], [[1], [2]], [[3]])
        with self.assertRaises(ValueError):
            matmul([[1], [2, 3]], IDENTITY)

    def test_bigram_ignores_earlier_prefix(self):
        self.assertEqual(bigram_distribution(["A", "C"]), bigram_distribution(["B", "C"]))
        self.assertEqual(bigram_distribution(["C"]), [0.2, 0.3, 0.5])

    def test_rnn_history_and_weight_sharing(self):
        positive = rnn_states([[1], [0]], [[1]], [[0.5]], [0])
        expected = math.tanh(0.5 * math.tanh(1))
        self.assertAlmostEqual(positive[-1][0], expected)
        negative = rnn_states([[-1], [0]], [[1]], [[0.5]], [0])
        self.assertAlmostEqual(negative[-1][0], -expected)
        resumed = rnn_states([[0]], [[1]], [[0.5]], [0], initial=positive[0])
        self.assertEqual(resumed, positive[1:])

    def test_rnn_zero_recurrence_loses_history(self):
        first = rnn_states([[1], [0]], [[1]], [[0]], [0])
        second = rnn_states([[-1], [0]], [[1]], [[0]], [0])
        self.assertEqual(first[-1], second[-1])

    def test_copy_target_shortcut_independent_probability(self):
        # With three classes, correct copied-class probability is 1/(1+2 exp(-10)).
        same = math.log1p(2 * math.exp(-10))
        self.assertAlmostEqual(nll([10, 0, 0], 0), same)
        self.assertAlmostEqual(nll([10, 0, 0], 1), 10 + same)

    def test_report_has_no_nonfinite_json_numbers(self):
        import json
        json.dumps(build_report(), allow_nan=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
