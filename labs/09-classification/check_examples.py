"""Check mathematical identities, real updates, numeric extremes and label contracts."""

import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from classification import (
    binary_logits_loss,
    central_gradient,
    dataset,
    evaluate_history,
    features,
    fit,
    model_loss_gradient,
    multiclass_logits_loss,
    stable_sigmoid,
)


class ClassificationChecks(unittest.TestCase):
    def test_features_and_substrings_are_explicit(self):
        encoded = features(["解释矩阵的含义", "给我 Python 代码", "代码代码", "为什么"])
        np.testing.assert_array_equal(encoded, [[2, 1, 0], [0, 0, 2], [0, 0, 1], [1, 0, 0]])

    def test_different_intents_can_have_identical_features(self):
        encoded = features(["请用 Python 代码解释计算过程",
                            "请解释不用 Python 代码计算的原因"])
        np.testing.assert_array_equal(encoded[0], [1, 1, 2])
        np.testing.assert_array_equal(encoded[0], encoded[1])
        theta = np.array([-0.4, -0.2, 0.7, -0.1])
        _, _, probabilities = model_loss_gradient("binary", theta, encoded, [1, 0])
        self.assertEqual(probabilities[0], probabilities[1])

    def test_sigmoid_extremes_and_symmetry(self):
        z = np.array([-1000, -2, 0, 2, 1000], dtype=np.float64)
        with np.errstate(over="raise", invalid="raise"):
            p = stable_sigmoid(z)
        self.assertTrue(np.isfinite(p).all())
        self.assertTrue((np.diff(p) > 0).all())
        self.assertEqual(p[2], 0.5)
        np.testing.assert_allclose(p + stable_sigmoid(-z), np.ones(5))
        self.assertEqual(float(stable_sigmoid(0.0)), 0.5)

    def test_binary_hand_calculation(self):
        loss, gradient, probabilities = binary_logits_loss([0, 0], [0, 1])
        self.assertAlmostEqual(loss, math.log(2))
        np.testing.assert_array_equal(probabilities, [0.5, 0.5])
        np.testing.assert_array_equal(gradient, [0.25, -0.25])
        x = np.array([[0., 0., 2.]])
        _, grad, _ = model_loss_gradient("binary", np.zeros(4), x, [1])
        np.testing.assert_array_equal(grad, [0., 0., -1., -0.5])
        _, _, after = model_loss_gradient("binary", -0.3 * grad, x, [1])
        self.assertAlmostEqual(after[0], 1 / (1 + math.exp(-0.75)))

    def test_signed_and_unsigned_labels_agree(self):
        for function, z in (
            (binary_logits_loss, np.array([0.3, -0.7])),
            (multiclass_logits_loss, np.array([[0.2, -0.1, 0.4], [0.3, 0.8, -0.2]])),
        ):
            reference = function(z, np.array([0, 1], dtype=np.int64))
            for dtype in (np.int8, np.int32, np.uint8, np.uint32, np.uint64):
                with self.subTest(function=function.__name__, dtype=dtype):
                    result = function(z, np.array([0, 1], dtype=dtype))
                    self.assertEqual(result[0], reference[0])
                    np.testing.assert_array_equal(result[1], reference[1])
                    np.testing.assert_array_equal(result[2], reference[2])
            with self.assertRaises(ValueError):
                function(z, np.array([0, np.iinfo(np.uint64).max], dtype=np.uint64))

    def test_binary_extremes_and_small_correct_loss(self):
        for z, y, expected_loss, expected_gradient in (
            (1000, 0, 1000, 1), (-1000, 1, 1000, -1),
            (1000, 1, 0, 0), (-1000, 0, 0, 0)
        ):
            loss, gradient, _ = binary_logits_loss([z], [y])
            self.assertEqual(loss, expected_loss)
            self.assertEqual(gradient[0], expected_gradient)
        loss, gradient, _ = binary_logits_loss([50], [1])
        self.assertGreater(loss, 0)
        self.assertLess(gradient[0], 0)
        self.assertAlmostEqual(loss / math.exp(-50), 1, places=12)
        numerical = central_gradient(lambda t: binary_logits_loss(t, [1])[0], [50], h=1e-3)
        np.testing.assert_allclose(gradient, numerical, rtol=1e-6, atol=0)

    def test_multiclass_hand_calculation(self):
        loss, gradient, probabilities = multiclass_logits_loss([[math.log(2), 0, 0]], [1])
        self.assertAlmostEqual(loss, math.log(4))
        np.testing.assert_allclose(probabilities, [[0.5, 0.25, 0.25]])
        np.testing.assert_allclose(gradient, [[0.5, -0.75, 0.25]])

    def test_multiclass_extremes_keep_finite_loss(self):
        z = [[1000, -1000, 0], [-1000, 1000, 0]]
        loss, gradient, probabilities = multiclass_logits_loss(z, [1, 1])
        self.assertEqual(loss, 1000)
        np.testing.assert_array_equal(probabilities, [[1, 0, 0], [0, 1, 0]])
        np.testing.assert_array_equal(gradient, [[0.5, -0.5, 0], [0, 0, 0]])
        self.assertTrue(np.isfinite(gradient).all())

    def test_row_shift_invariance_and_zero_gradient_sum(self):
        z = np.array([[0.2, -0.7, 1.3], [-2.0, 0.4, 0.1]])
        loss, gradient, p = multiclass_logits_loss(z, [0, 2])
        shifted_loss, shifted_gradient, shifted_p = multiclass_logits_loss(
            z + np.array([[1000.0], [-1000.0]]), [0, 2]
        )
        self.assertAlmostEqual(loss, shifted_loss, places=12)
        np.testing.assert_allclose(p, shifted_p, rtol=0, atol=1e-13)
        np.testing.assert_allclose(gradient, shifted_gradient, rtol=0, atol=1e-13)
        np.testing.assert_allclose(gradient.sum(axis=1), [0, 0], atol=1e-15)

    def test_binary_equals_two_class_softmax_with_zero_reference(self):
        z = np.array([-3.0, 0.2, 2.0])
        labels = np.array([1, 0, 1])
        binary_loss, binary_gradient, binary_p = binary_logits_loss(z, labels)
        softmax_loss, softmax_gradient, softmax_p = multiclass_logits_loss(
            np.column_stack([np.zeros_like(z), z]), labels
        )
        self.assertAlmostEqual(binary_loss, softmax_loss)
        np.testing.assert_allclose(binary_p, softmax_p[:, 1])
        np.testing.assert_allclose(binary_gradient, softmax_gradient[:, 1])

    def test_mean_sum_and_duplication(self):
        for mode, loss_function, z, y in (
            ("binary", binary_logits_loss, np.array([-1., 0.3, 2.]), [0, 1, 1]),
            ("multiclass", multiclass_logits_loss,
             np.array([[1., 0., 0.], [0., 2., 0.], [0., 0., 3.]]), [0, 1, 2]),
        ):
            with self.subTest(mode=mode):
                mean_loss, mean_gradient, _ = loss_function(z, y)
                sum_loss, sum_gradient, _ = loss_function(z, y, "sum")
                self.assertAlmostEqual(sum_loss, mean_loss * 3)
                np.testing.assert_allclose(sum_gradient, mean_gradient * 3)
                duplicate_loss, _, _ = loss_function(np.concatenate([z, z]), y + y)
                self.assertAlmostEqual(duplicate_loss, mean_loss)

    def test_logit_gradients_by_independent_forward_formulas(self):
        z = np.array([-0.7, 0.2, 1.1])
        y = np.array([0, 1, 1])
        _, analytic, _ = binary_logits_loss(z, y)
        def forward_binary(t):
            p = 1 / (1 + np.exp(-t))
            return float(-(y*np.log(p)+(1-y)*np.log1p(-p)).mean())
        np.testing.assert_allclose(analytic, central_gradient(forward_binary, z),
                                   rtol=1e-6, atol=1e-8)
        logits = np.array([[0.2, -0.4, 0.9], [-0.3, 0.1, 0.7]])
        targets = [1, 2]
        _, gradient, _ = multiclass_logits_loss(logits, targets)
        def forward_multi(flat):
            matrix = flat.reshape(2, 3)
            p = np.exp(matrix) / np.exp(matrix).sum(axis=1, keepdims=True)
            return float(-np.log(p[np.arange(2), targets]).mean())
        np.testing.assert_allclose(gradient.ravel(),
                                   central_gradient(forward_multi, logits.ravel()),
                                   rtol=1e-6, atol=1e-8)

    def test_matrix_gradients_with_unequal_feature_and_class_counts(self):
        x = np.array([[1., 0.], [0., 2.], [-0.5, 1.], [0.3, -0.2]])
        for mode, size, y in (("binary", 3, [0, 1, 0, 1]),
                              ("multiclass", 9, [0, 2, 1, 0])):
            for theta in (np.zeros(size), np.linspace(-0.3, 0.4, size)):
                _, analytic, _ = model_loss_gradient(mode, theta, x, y)
                for h in (1e-3, 1e-5):
                    numerical = central_gradient(
                        lambda t: model_loss_gradient(mode, t, x, y)[0], theta, h
                    )
                    np.testing.assert_allclose(analytic, numerical, rtol=2e-6, atol=1e-8)

    def test_matrix_hand_gradient(self):
        x = np.array([[1., 0.], [0., 2.]])
        _, gradient, _ = model_loss_gradient("multiclass", np.zeros(9), x, [0, 2])
        np.testing.assert_allclose(gradient[:6].reshape(2, 3),
                                   [[-1/3, 1/6, 1/6], [1/3, 1/3, -2/3]])
        np.testing.assert_allclose(gradient[6:], [-1/6, 1/3, -1/6])

    def test_fixed_training_decreases_loss_and_checks_baseline(self):
        for mode in ("binary", "multiclass"):
            with self.subTest(mode=mode):
                x, y = dataset("train", mode)
                xv, yv = dataset("valid", mode)
                _, history = fit(mode, x, y)
                self.assertEqual(len(history), 401)
                loss = np.array([row["train_loss"] for row in history])
                self.assertTrue((np.diff(loss) < 0).all())
                self.assertLess(loss[-1], loss[0])
                evaluated = evaluate_history(mode, history, xv, yv)
                self.assertEqual(evaluated[-1]["validation_accuracy"], 1)
                self.assertLess(evaluated[-1]["validation_loss"],
                                0.6365141682948128 if mode == "binary" else math.log(3))

    def test_validation_cannot_modify_parameters_or_training_history(self):
        for mode in ("binary", "multiclass"):
            x, y = dataset("train", mode)
            xv, yv = dataset("valid", mode)
            theta, history = fit(mode, x, y, steps=5)
            original = json.dumps(history)
            before = theta.copy()
            normal = evaluate_history(mode, history, xv, yv)
            classes = 2 if mode == "binary" else 3
            changed = evaluate_history(mode, history, xv, (yv+1) % classes)
            self.assertEqual(json.dumps(history), original)
            np.testing.assert_array_equal(theta, before)
            self.assertNotEqual(normal[-1]["validation_loss"], changed[-1]["validation_loss"])

    def test_label_shape_dtype_range_and_reduction_checks(self):
        for function, z, classes in (
            (binary_logits_loss, [0., 0.], 2),
            (multiclass_logits_loss, [[0., 0., 0.], [0., 0., 0.]], 3),
        ):
            for labels in ([[0], [1]], [0.0, 1.0], [0, classes], [-1, 1], [0], [True, False]):
                with self.subTest(labels=labels), self.assertRaises(ValueError):
                    function(z, labels)
            with self.assertRaises(ValueError):
                function(z, [0, 1], reduction="none")
        for z, y in (([], []), ([np.inf], [0]), ([np.nan], [1]), ([[0]], [0])):
            with self.assertRaises(ValueError):
                binary_logits_loss(z, y)
        for z, y in (([], []), ([0, 1], [0]), ([[0]], [0]), ([[np.inf, 0]], [0])):
            with self.assertRaises(ValueError):
                multiclass_logits_loss(z, y)

    def test_bad_shapes_parameters_and_steps(self):
        x, y = dataset("train", "binary")
        with self.assertRaises(ValueError):
            model_loss_gradient("binary", [0, 0], x, y)
        with self.assertRaises(ValueError):
            model_loss_gradient("binary", np.zeros(4), x[:, :2], y)
        for steps in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                fit("binary", x, y, steps=steps)
        for rate in (0, -1, np.inf, np.nan):
            with self.assertRaises(ValueError):
                fit("binary", x, y, learning_rate=rate)

    def test_cli_saves_real_history_and_refuses_overwrite(self):
        script = Path(__file__).with_name("classification.py")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            command = [sys.executable, "-X", "utf8", str(script), "--mode", "multiclass",
                       "--steps", "2", "--output-dir", str(output)]
            subprocess.run(command, capture_output=True, check=True)
            original = (output / "history.csv").read_bytes()
            with (output / "history.csv").open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 3)
            self.assertEqual(len(json.loads(rows[-1]["parameters"])), 12)
            metadata = json.loads((output / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["configuration"]["steps"], 2)
            second = subprocess.run(command, capture_output=True)
            self.assertEqual(second.returncode, 2)
            self.assertEqual((output / "history.csv").read_bytes(), original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
