"""Tests use known probabilities, numerical differentiation and symmetry."""
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import constitutional_feedback as c


class FeedbackChecks(unittest.TestCase):
    def test_normalization_known_three_to_one(self):
        self.assertAlmostEqual(c.probability_a(math.log(.3), math.log(.1)), .75)

    def test_common_shift_and_extreme_input(self):
        self.assertAlmostEqual(c.probability_a(-2, -4), c.probability_a(998, 996))
        self.assertEqual(c.probability_a(1000, -1000), 1)

    def test_clamp_boundary_and_middle(self):
        self.assertEqual([c.soften(q) for q in (0, .4, .55, .6, 1)], [.4, .4, .55, .6, .6])

    def test_equal_scores_loss_is_log_two(self):
        for q in (0, .4, .6, 1):
            self.assertAlmostEqual(c.preference_loss(2, 2, q), math.log(2))

    def test_two_parameter_gradients_by_finite_difference(self):
        epsilon = 1e-5
        for a, b, q in ((.2, -.4, .6), (-2, 1, .9), (1, -1, .1)):
            row = c.one_update(a, b, q, .01)
            da = (c.preference_loss(a+epsilon,b,q) - c.preference_loss(a-epsilon,b,q))/(2*epsilon)
            db = (c.preference_loss(a,b+epsilon,q) - c.preference_loss(a,b-epsilon,q))/(2*epsilon)
            self.assertAlmostEqual(row['gradients']['score_a'], da, places=8)
            self.assertAlmostEqual(row['gradients']['score_b'], db, places=8)

    def test_hand_calculated_one_step(self):
        row = c.one_update(0, 0, .6, .5)
        self.assertAlmostEqual(row['after']['score_a'], .05)
        self.assertAlmostEqual(row['after']['score_b'], -.05)
        self.assertAlmostEqual(row['after']['probability_a'], 1/(1+math.exp(-.1)))
        self.assertLess(row['after']['loss'], row['before']['loss'])

    def test_actual_gap_update_has_factor_two(self):
        row = c.one_update(.2, -.3, .8, .1)
        self.assertAlmostEqual(
            row['after']['score_a']-row['after']['score_b'],
            .5-2*.1*row['gradients']['score_a'])

    def test_swap_loss_probability_and_updated_parameters(self):
        row = c.one_update(.7, -.2, .6, .3)
        flipped = c.one_update(-.2, .7, .4, .3)
        for stage in ('before', 'after'):
            self.assertAlmostEqual(row[stage]['probability_a']+flipped[stage]['probability_a'], 1)
            self.assertAlmostEqual(row[stage]['loss'], flipped[stage]['loss'])
            self.assertAlmostEqual(row[stage]['score_a'], flipped[stage]['score_b'])

    def test_predicted_point_eight_has_opposite_directions(self):
        hard = c.one_update(math.log(4), 0, 1, .5)
        soft = c.one_update(math.log(4), 0, .6, .5)
        self.assertGreater(hard['after']['probability_a'], .8)
        self.assertLess(soft['after']['probability_a'], .8)

    def test_soft_optimum_does_not_move(self):
        row = c.one_update(math.log(1.5), 0, .6, .5)
        self.assertAlmostEqual(row['after']['score_a'], row['before']['score_a'])
        self.assertAlmostEqual(row['after']['score_b'], 0)

    def test_scalar_score_sum_is_preserved(self):
        row = c.one_update(.4, -.7, .9, .2)
        self.assertAlmostEqual(row['after']['score_a']+row['after']['score_b'], -.3)

    def test_large_step_can_increase_loss(self):
        row = c.one_update(0, 0, .6, 100)
        self.assertGreater(row['after']['loss'], row['before']['loss'])

    def test_tie_remains_tie(self):
        report = c.make_report(target=.5)
        self.assertEqual(report['updates']['hard']['target_a'], .5)
        self.assertEqual(report['updates']['hard']['after']['probability_a'], .5)

    def test_invalid_inputs(self):
        calls = [lambda: c.one_update(0,0,1.1,.1), lambda: c.one_update(0,0,.6,0),
                 lambda: c.one_update(0,0,.6,float('nan')),
                 lambda: c.probability_a(float('inf'),0),
                 lambda: c.soften(.5,.7,.3)]
        for call in calls:
            with self.assertRaises(ValueError): call()

    def test_cli_writes_report_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory(prefix='cai-check-') as temp:
            destination = Path(temp)/'run'
            command = [sys.executable, '-X', 'utf8', str(Path(c.__file__)), '--out', str(destination)]
            first = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(first.returncode, 0, first.stderr)
            payload = (destination/'report.json').read_bytes()
            self.assertEqual(json.loads(payload)['experiment'], 'synthetic_two_scalar_reward_model_one_sgd_step')
            second = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual((destination/'report.json').read_bytes(), payload)


if __name__ == '__main__':
    unittest.main(verbosity=2)
