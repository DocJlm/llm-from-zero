"""Targeted gradient, optimization, isolation and persisted-history checks."""

import csv
import json
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np

from gradient_regression import (
    attach_validation,
    branch_loss_and_gradient,
    central_gradient,
    fit,
    regression_loss_and_gradient,
    save_run,
    split_arrays,
)


class GradientRegressionChecks(unittest.TestCase):
    def setUp(self):
        self.x, self.y, self.xv, self.yv = split_arrays()

    def test_single_variable_derivative_and_step_error(self):
        f = lambda theta: theta[0] ** 3
        self.assertAlmostEqual(central_gradient(f, [2.0], h=0.1)[0], 12.01)
        self.assertAlmostEqual(central_gradient(f, [2.0], h=0.001)[0], 12.000001)
        self.assertEqual(central_gradient(lambda theta: abs(theta[0]), [0.0])[0], 0)
        # A centered numerical zero does not make abs differentiable at zero.
        self.assertEqual((abs(-0.001) - abs(0)) / -0.001, -1)

    def test_branch_accumulation_matches_expanded_polynomial(self):
        for x in (-4.0, -1.0, 0.0, 2.0, 4.5):
            loss, gradient = branch_loss_and_gradient(x)
            self.assertAlmostEqual(loss, x ** 4 + 6 * x ** 3 + 9 * x ** 2)
            self.assertAlmostEqual(gradient, 4 * x ** 3 + 18 * x ** 2 + 18 * x)
        self.assertEqual(branch_loss_and_gradient(2), (100, 140))
        self.assertNotEqual(140, 60)  # Overwriting the first path loses its 80.

    def test_branch_gradient_by_forward_only_difference(self):
        for x in (-2.5, 0.3, 2.0):
            _, gradient = branch_loss_and_gradient(x)
            numerical = central_gradient(lambda t: (t[0] ** 2 + 3 * t[0]) ** 2, [x])
            np.testing.assert_allclose([gradient], numerical, rtol=1e-6, atol=1e-8)

    def test_initial_hand_calculation_and_simultaneous_update(self):
        loss, gradient = regression_loss_and_gradient([0, 0], self.x, self.y)
        self.assertEqual(loss, 54.75)
        np.testing.assert_array_equal(gradient, [-50, -13.5])
        theta, history = fit(self.x, self.y, learning_rate=0.05, steps=1)
        np.testing.assert_allclose(theta, [2.5, 0.675])
        self.assertAlmostEqual(history[-1]["train_mse"], 3.093125)
        self.assertEqual(len(history), 2)

    def test_regression_gradient_at_multiple_parameters(self):
        def forward_only(t):
            prediction = t[0] * self.x + t[1]
            return float(np.mean((prediction - self.y) ** 2))

        for theta in ([0.0, 0.0], [0.7, -0.2], [-1.0, 2.5], [1.9, 1.05]):
            _, analytic = regression_loss_and_gradient(theta, self.x, self.y)
            for h in (1e-3, 1e-5):
                numerical = central_gradient(forward_only, theta, h)
                np.testing.assert_allclose(analytic, numerical, rtol=1e-6, atol=1e-8)

    def test_numerical_gradient_preserves_parameters(self):
        theta = np.array([2.0, 1.0])
        before = theta.copy()
        result = central_gradient(lambda t: (2 * t[0] + t[1] - 6) ** 2, theta)
        np.testing.assert_allclose(result, [-4, -2])
        np.testing.assert_array_equal(theta, before)
        # Integer input is converted before adding a floating perturbation.
        np.testing.assert_allclose(
            central_gradient(lambda t: t[0] ** 2, [2]), [4]
        )

    def test_numerical_gradient_rejects_bad_step_or_function(self):
        for h in (0, -1, math.nan, math.inf, 1e-30):
            with self.subTest(h=h), self.assertRaises(ValueError):
                central_gradient(lambda t: t[0] ** 2, [2.0], h)
        with self.assertRaises(ValueError):
            central_gradient(lambda t: math.inf, [1.0])

    def test_learning_decreases_and_matches_least_squares(self):
        theta, history = fit(self.x, self.y)
        losses = np.array([row["train_mse"] for row in history])
        self.assertEqual(len(history), 601)
        self.assertTrue((np.diff(losses) <= 1e-12).all())
        np.testing.assert_allclose(theta, [1.9, 1.05], rtol=0, atol=3e-6)
        self.assertAlmostEqual(losses[-1], 0.1625, places=10)
        A = np.column_stack([self.x, np.ones_like(self.x)])
        oracle = np.linalg.lstsq(A, self.y, rcond=None)[0]
        np.testing.assert_allclose(theta, oracle, rtol=0, atol=3e-6)

    def test_bad_learning_rate_can_increase_loss(self):
        _, history = fit(self.x, self.y, learning_rate=0.2, steps=1)
        self.assertAlmostEqual(history[-1]["train_mse"], 837.59)
        self.assertGreater(history[-1]["train_mse"], history[0]["train_mse"])

    def test_input_scale_changes_optimization(self):
        original_loss, original_gradient = regression_loss_and_gradient(
            [0, 0], self.x, self.y
        )
        scaled_loss, scaled_gradient = regression_loss_and_gradient(
            [0, 0], 100 * self.x, self.y
        )
        self.assertEqual(original_loss, scaled_loss)
        self.assertEqual(scaled_gradient[0], original_gradient[0] * 100)
        _, history = fit(100 * self.x, self.y, steps=1)
        self.assertGreater(history[-1]["train_mse"], 1e9)
        np.testing.assert_allclose(
            1.9 * self.x + 1.05, (1.9 / 100) * (100 * self.x) + 1.05
        )

    def test_normalization_uses_train_statistics_and_maps_back(self):
        mean, scale = self.x.mean(), self.x.std(ddof=0)
        z = (self.x - mean) / scale
        zv = (self.xv - mean) / scale
        theta_z, _ = fit(z, self.y)
        w, b = theta_z[0] / scale, theta_z[1] - theta_z[0] * mean / scale
        np.testing.assert_allclose([w, b], [1.9, 1.05], rtol=0, atol=1e-9)
        np.testing.assert_allclose(
            w * self.xv + b, theta_z[0] * zv + theta_z[1]
        )
        self.assertNotEqual(self.x.mean(), np.concatenate([self.x, self.xv]).mean())

    def test_validation_does_not_change_training_history(self):
        theta, history = fit(self.x, self.y, steps=20)
        original_history = [row.copy() for row in history]
        before = theta.copy()
        normal = attach_validation(history, self.xv, self.yv)
        changed = attach_validation(history, self.xv, self.yv * 10)
        np.testing.assert_array_equal(theta, before)
        self.assertEqual(history, original_history)
        self.assertNotEqual(normal[-1]["validation_mse"], changed[-1]["validation_mse"])
        self.assertEqual(normal[-1]["train_mse"], changed[-1]["train_mse"])

    def test_duplicate_rows_preserve_mean_loss_and_gradient(self):
        theta = [0.3, -0.1]
        loss, grad = regression_loss_and_gradient(theta, self.x, self.y)
        duplicated_loss, duplicated_grad = regression_loss_and_gradient(
            theta, np.tile(self.x, 2), np.tile(self.y, 2)
        )
        self.assertAlmostEqual(loss, duplicated_loss)
        np.testing.assert_allclose(grad, duplicated_grad)

    def test_shape_and_nonfinite_inputs_are_rejected(self):
        cases = [
            ([0, 0], [], []),
            ([0, 0], [[1], [2]], [3, 5]),
            ([0, 0], [1, 2], [3]),
            ([0], [1], [2]),
            ([0, math.nan], [1], [2]),
            ([0, 0], [math.inf], [2]),
            ([0, 0], [1], [math.nan]),
        ]
        for theta, x, y in cases:
            with self.subTest(theta=theta, x=x, y=y), self.assertRaises(ValueError):
                regression_loss_and_gradient(theta, x, y)
        with self.assertRaises(FloatingPointError):
            regression_loss_and_gradient([1e200, 0], [1e200], [0])

    def test_fit_configuration_and_zero_steps(self):
        theta, history = fit(self.x, self.y, steps=0, initial=[1, 2])
        np.testing.assert_array_equal(theta, [1, 2])
        self.assertEqual(len(history), 1)
        for rate in (-0.1, 0, math.inf, math.nan):
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                fit(self.x, self.y, learning_rate=rate)
        for steps in (-1, 1.5, True):
            with self.subTest(steps=steps), self.assertRaises(ValueError):
                fit(self.x, self.y, steps=steps)

    def test_saved_history_is_real_and_not_overwritten(self):
        _, history = fit(self.x, self.y, steps=3)
        complete = attach_validation(history, self.xv, self.yv)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            save_run(output, complete, {"steps": 3, "final": complete[-1]})
            with (output / "history.csv").open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 4)
            self.assertEqual(int(rows[-1]["step"]), 3)
            self.assertEqual(float(rows[-1]["train_mse"]), complete[-1]["train_mse"])
            metadata = json.loads((output / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["final"], complete[-1])
            with self.assertRaises(FileExistsError):
                save_run(output, complete, {})

    def test_exercise_two_record_update(self):
        loss, gradient = regression_loss_and_gradient([1, 0], [1, 2], [3, 5])
        self.assertEqual(loss, 6.5)
        np.testing.assert_array_equal(gradient, [-8, -5])
        theta, history = fit([1, 2], [3, 5], learning_rate=0.1, steps=1, initial=[1, 0])
        np.testing.assert_allclose(theta, [1.8, 0.5])
        self.assertAlmostEqual(history[-1]["train_mse"], 0.65)


if __name__ == "__main__":
    unittest.main(verbosity=2)
