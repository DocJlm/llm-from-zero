"""Independent arithmetic identities for the CAI teaching design."""
import importlib.util
import math
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    'cai_arithmetic', Path(__file__).with_name('claude-constitutional-arithmetic.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ArithmeticChecks(unittest.TestCase):
    def test_probability_three_to_one(self):
        self.assertAlmostEqual(m.pair_target(math.log(3), 0), .75)

    def test_probability_shift_invariance(self):
        self.assertAlmostEqual(m.pair_target(-2, -4), m.pair_target(998, 996))

    def test_exchange_is_complement(self):
        self.assertAlmostEqual(m.pair_target(-.4, -1.8) + m.pair_target(-1.8, -.4), 1)

    def test_extreme_scores_are_finite(self):
        self.assertEqual(m.pair_target(1000, -1000), 1)
        self.assertTrue(math.isfinite(m.pair_loss(1000, .4)))

    def test_clamp_preserves_middle_and_bounds(self):
        self.assertEqual([m.clamp_target(q) for q in (0, .4, .55, .6, 1)], [.4, .4, .55, .6, .6])

    def test_equal_scores_have_log_two_loss(self):
        for q in (0, .2, .6, 1):
            self.assertAlmostEqual(m.pair_loss(0, q), math.log(2))

    def test_gradient_by_finite_difference(self):
        h = 1e-5
        for d, q in ((-3, .2), (.4, .6), (4, .99)):
            finite = (m.pair_loss(d+h, q) - m.pair_loss(d-h, q))/(2*h)
            self.assertAlmostEqual(m.pair_gradient(d, q), finite, places=8)

    def test_soft_target_optimum(self):
        q = .6
        gap = math.log(q/(1-q))
        self.assertAlmostEqual(m.pair_gradient(gap, q), 0)
        self.assertLess(m.pair_loss(gap, q), m.pair_loss(gap + 1, q))
        self.assertLess(m.pair_loss(gap, q), m.pair_loss(gap - 1, q))

    def test_softening_can_reverse_gradient(self):
        gap = math.log(4)  # predicted p=.8
        self.assertLess(m.pair_gradient(gap, 1), 0)
        self.assertGreater(m.pair_gradient(gap, .6), 0)

    def test_equal_rewards_preserve_reference(self):
        actual = m.exact_policy([.2, .3, .5], [8, 8, 8], .4)
        for a, b in zip(actual, [.2, .3, .5]):
            self.assertAlmostEqual(a, b)

    def test_closed_form_two_choices(self):
        policy = m.exact_policy([.5, .5], [math.log(3), 0], 1)
        self.assertAlmostEqual(policy[0], .75)
        self.assertAlmostEqual(policy[1], .25)

    def test_optimum_gap_is_beta_times_kl(self):
        reference, rewards, beta = [.2, .3, .5], [.3, -.2, 1.2], .7
        optimum = m.exact_policy(reference, rewards, beta)
        for candidate in ([.3, .3, .4], [.6, .2, .2], reference):
            gap = m.objective(optimum, rewards, reference, beta) - m.objective(candidate, rewards, reference, beta)
            self.assertAlmostEqual(gap, beta*m.kl(candidate, optimum))
            self.assertGreater(gap, 0)

    def test_constructed_proxy_failure(self):
        rows = m.result()['policies']
        for earlier, later in zip(rows, rows[1:]):
            self.assertGreater(later['expected_proxy_reward'], earlier['expected_proxy_reward'])
            self.assertLess(later['expected_exact_correctness'], earlier['expected_exact_correctness'])

    def test_invalid_inputs_rejected(self):
        bad_calls = [lambda: m.pair_target(float('nan'), 0),
                     lambda: m.clamp_target(1.1),
                     lambda: m.clamp_target(.5, .6, .4),
                     lambda: m.exact_policy([.4, .4], [1, 2], 1),
                     lambda: m.exact_policy([.5, .5], [1, 2], 0),
                     lambda: m.kl([1.0], [.5, .5])]
        for call in bad_calls:
            with self.assertRaises(ValueError):
                call()


if __name__ == '__main__':
    unittest.main(verbosity=2)
