"""Independent closed forms, enumeration and finite-difference checks."""
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import mimo_v2_arithmetic as lab


class ArithmeticChecks(unittest.TestCase):
    def close_vector(self, actual, expected, places=10):
        self.assertEqual(len(actual), len(expected))
        for a, b in zip(actual, expected):
            self.assertAlmostEqual(a, b, places=places)

    def test_uniform_sink_has_known_average(self):
        result = lab.sink_attention([0, 0], [[2, 0], [0, 2]], 0)
        self.close_vector(result["real_weights"], [1/3, 1/3])
        self.close_vector(result["output"], [2/3, 2/3])
        self.assertAlmostEqual(result["real_mass"] + result["sink_weight"], 1)

    def test_shift_scores_and_sink_together(self):
        original = lab.sink_attention([-3, 2], [[-1, 5], [2, 4]], 1)
        shifted = lab.sink_attention([997, 1002], [[-1, 5], [2, 4]], 1001)
        self.close_vector(original["output"], shifted["output"])
        changed = lab.sink_attention([997, 1002], [[-1, 5], [2, 4]], 1)
        self.assertGreater(changed["real_mass"], original["real_mass"])

    def test_sink_limits_and_signed_values(self):
        values = [[-2, 3], [4, -1]]
        absent = lab.sink_attention([0, 0], values, -1000)
        dominant = lab.sink_attention([0, 0], values, 1000)
        self.close_vector(absent["output"], [1, 1])
        self.close_vector(dominant["output"], [0, 0])

    def test_causal_window_by_membership(self):
        for length in (1, 7, 150):
            for window in (1, 3, 128):
                for position in range(length):
                    # Definition by distances, not the implementation's range boundaries.
                    expected = [key for key in range(length) if 0 <= position-key < window]
                    self.assertEqual(lab.causal_window_positions(position, length, window), expected)

    def test_future_value_cannot_change_masked_output(self):
        scores, values = [0]*7, [[float(x)] for x in range(7)]
        ids = lab.causal_window_positions(3, 7, 2)
        before = lab.sink_attention([scores[i] for i in ids], [values[i] for i in ids], 0)
        values[6] = [1e100]
        after = lab.sink_attention([scores[i] for i in ids], [values[i] for i in ids], 0)
        self.assertEqual(before, after)

    def test_actual_layer_schedule(self):
        self.assertEqual(len(lab.LAYER_PATTERN), 48)
        self.assertEqual([i for i, local in enumerate(lab.LAYER_PATTERN) if not local], [0,5,11,17,23,29,35,41,47])

    def test_kv_against_per_position_per_layer_count(self):
        for length in (1, 64, 128, 129, 271):
            slots = 0
            for layer in range(48):
                global_layer = layer == 0 or layer % 6 == 5
                for key in range(length):
                    if global_layer or length-1-key < 128:
                        slots += 4 if global_layer else 8
            expected = slots * (192+128) * 2
            self.assertEqual(lab.kv_budget(length)["main_bytes"], expected)

    def test_published_shape_long_context_integer_result(self):
        self.assertEqual(lab.kv_budget(262144)["main_bytes"], 6065356800)
        self.assertEqual(lab.kv_budget(32768)["main_bytes"], 780533760)
        self.assertGreater(lab.kv_budget(64)["main_bytes"], lab.kv_budget(64)["all_global_comparator_bytes"])

    def test_kv_batch_precision_and_mtp(self):
        base = lab.kv_budget(32768)
        self.assertEqual(lab.kv_budget(32768, batch=3)["main_bytes"], 3*base["main_bytes"])
        self.assertEqual(lab.kv_budget(32768, bytes_per_element=1)["main_bytes"]*2, base["main_bytes"])
        self.assertEqual(lab.kv_budget(32768, mtp_heads=3)["mtp_bytes"], 1966080)

    def test_kl_identity_and_direction(self):
        p, q = [0.25, 0.75], [0.5, 0.5]
        self.assertEqual(lab.reverse_kl(p, p), 0)
        self.assertAlmostEqual(lab.reverse_kl(p, q), 0.25*math.log(0.5)+0.75*math.log(1.5))
        self.assertNotAlmostEqual(lab.reverse_kl(p, q), lab.reverse_kl(q, p))

    def test_kl_gradient_by_finite_differences(self):
        for logits, q in (([0.4,-0.2,0.8], [0.2,0.5,0.3]), ([-2,1], [0.8,0.2])):
            h = 1e-6
            finite = []
            for index in range(len(logits)):
                plus, minus = list(logits), list(logits)
                plus[index] += h
                minus[index] -= h
                finite.append((lab.reverse_kl(lab.softmax(plus), q)-lab.reverse_kl(lab.softmax(minus), q))/(2*h))
            actual = lab.direct_kl_gradient(lab.softmax(logits), q)
            self.close_vector(actual, finite, places=8)
            self.assertAlmostEqual(sum(actual), 0)

    def test_frozen_single_sample_surrogate_derivative(self):
        logits, q, mu, token = [0.4,-0.2,0.8], [0.2,0.5,0.3], [0.6,0.2,0.2], 1
        p = lab.softmax(logits)
        # Freeze these BEFORE perturbing the student's logits.
        advantage, weight = math.log(q[token]/p[token]), p[token]/mu[token]
        def loss(z):
            return -weight * advantage * math.log(lab.softmax(z)[token])
        finite = []
        for j in range(3):
            plus, minus = list(logits), list(logits)
            plus[j] += 1e-6
            minus[j] -= 1e-6
            finite.append((loss(plus)-loss(minus))/2e-6)
        self.close_vector(lab.sample_score_gradient(p,q,mu,token), finite, places=8)

    def test_importance_expectation_recovers_local_kl(self):
        p, q = lab.softmax([0.4,-0.2,0.8]), [0.2,0.5,0.3]
        for mu in ([0.6,0.2,0.2], [0.01,0.01,0.98], p):
            self.close_vector(lab.expected_rollout_gradient(p,q,mu), lab.direct_kl_gradient(p,q))

    def test_discard_is_zero_not_clamp(self):
        p, q, mu = [0.25,0.75], [0.5,0.5], [0.9,0.1]
        self.assertEqual(lab.sample_score_gradient(p,q,mu,1,(0.5,2)), [0,0])
        self.assertEqual(lab.expected_rollout_gradient(p,q,mu,(0.5,2)), [0,0])
        self.assertNotEqual(lab.direct_kl_gradient(p,q), [0,0])

    def test_invalid_inputs_fail_explicitly(self):
        bad_calls = [lambda: lab.sink_attention([math.nan], [[1]], 0),
                     lambda: lab.sink_attention([0,1], [[1],[2,3]], 0),
                     lambda: lab.kv_budget(0), lambda: lab.kv_budget(8, batch=True),
                     lambda: lab.kv_budget(8, mtp_heads=4),
                     lambda: lab.causal_window_positions(4,4,2),
                     lambda: lab.reverse_kl([0,1],[0.5,0.5]),
                     lambda: lab.reverse_kl([0.4,0.4],[0.5,0.5])]
        for call in bad_calls:
            with self.subTest(call=call), self.assertRaises(ValueError):
                call()

    def test_cli_preserves_existing_output(self):
        script = Path(__file__).with_name("mimo_v2_arithmetic.py")
        with tempfile.TemporaryDirectory() as root:
            destination = Path(root)/"result"
            command = [sys.executable, "-X", "utf8", str(script), "--out", str(destination)]
            first = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(first.returncode, 0, first.stderr)
            original = (destination/"report.json").read_bytes()
            second = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual((destination/"report.json").read_bytes(), original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
