"""Targeted numerical/behavior checks for the regularization lesson."""
from copy import deepcopy
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
import regularization as r


class RegularizationChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = r.run_suite()
        cls.runs = {run["config"]["name"]: run for run in cls.suite["runs"]}

    def test_one_record_hand_gradient(self):
        objective, mse, penalty, gw, gb = r.objective_gradient(
            [[.5, .25]], [4], [2, -1], 3, .1)
        self.assertEqual((objective, mse, penalty), (.3125, .0625, .25))
        np.testing.assert_allclose(gw, [-.05, -.225], rtol=0, atol=1e-15)
        self.assertEqual(gb, -.5)
        np.testing.assert_allclose(np.array([2, -1]) - .2 * gw, [2.01, -.955])
        self.assertEqual(3 - .2 * gb, 3.1)

    def test_central_difference_including_bias(self):
        X = np.array([[-.7, .49], [.2, .04], [.9, .81]], dtype=np.float64)
        y = np.array([2, 1, 3], dtype=np.float64)
        theta = np.array([.4, -.3, 1.2])
        lam = .17
        def objective(t):
            return r.objective_gradient(X, y, t[:2], t[2], lam)[0]
        _, _, _, gw, gb = r.objective_gradient(X, y, theta[:2], theta[2], lam)
        numerical = []
        for i in range(len(theta)):
            plus, minus = theta.copy(), theta.copy()
            plus[i] += 1e-6
            minus[i] -= 1e-6
            numerical.append((objective(plus) - objective(minus)) / 2e-6)
        np.testing.assert_allclose(np.r_[gw, gb], numerical, rtol=1e-7, atol=1e-8)

    def test_l2_zero_and_bias_exclusion(self):
        X, y, w, b = [[.2], [.8]], [1, 3], [2], 4
        plain = r.objective_gradient(X, y, w, b, 0)
        penalized = r.objective_gradient(X, y, w, b, .3)
        self.assertEqual(plain[0], plain[1])
        self.assertEqual(plain[2], 0)
        self.assertAlmostEqual(penalized[2], .6)
        self.assertAlmostEqual(penalized[3][0] - plain[3][0], .6)
        self.assertEqual(penalized[4], plain[4])

    def test_mean_reduction_is_invariant_to_batch_duplication(self):
        X = np.array([[.2, .04], [.8, .64]])
        y, w = np.array([1., 3.]), np.array([2., -1.])
        a = r.objective_gradient(X, y, w, .1, .2)
        b = r.objective_gradient(np.tile(X, (3, 1)), np.tile(y, 3), w, .1, .2)
        np.testing.assert_allclose(a[:3], b[:3])
        np.testing.assert_allclose(a[3], b[3])
        self.assertAlmostEqual(a[4], b[4])

    def test_features_fit_training_only_and_shapes(self):
        f = r.Features.fit(r.TRAIN_X, 5)
        self.assertEqual((f.center, f.scale, f.degree), (6, 5, 5))
        X = f.transform(r.TRAIN_X)
        self.assertEqual(X.shape, (6, 5))
        np.testing.assert_allclose(X[3], [.2, .04, .008, .0016, .00032])
        f.transform([-100, 200])
        self.assertEqual((f.center, f.scale), (6, 5))
        self.assertEqual(r.Features.fit([3, 3], 1).scale, 1)

    def test_same_prediction_different_penalty_after_rescaling(self):
        X, w, y = np.array([[.2], [.5]]), np.array([2.]), np.array([1., 2.])
        first = r.objective_gradient(X, y, w, 1, .1)
        second = r.objective_gradient(100 * X, y, w / 100, 1, .1)
        self.assertAlmostEqual(first[1], second[1])
        self.assertAlmostEqual(second[2], first[2] / 10000)

    def test_plain_sgd_weight_decay_algebra(self):
        w = np.array([2., -1., .4])
        data_gradient = np.array([-.5, .2, 1.3])
        eta, lam = .05, .17
        coupled = w - eta * (data_gradient + lam * w)
        decayed = (1 - eta * lam) * w - eta * data_gradient
        np.testing.assert_allclose(coupled, decayed, rtol=1e-15, atol=1e-15)

    def test_stopper_best_and_patience_reference_are_distinct(self):
        stopper = r.EarlyStopper(2, .01)
        stopped = []
        for step, value in enumerate([1., .8, .795, .81]):
            w = np.array([float(step)])
            stopped.append(stopper.observe(step, value, w, step + .5))
            w[0] = 999  # Stored checkpoint must survive an in-place mutation.
        self.assertEqual(stopped, [False, False, False, True])
        self.assertEqual(stopper.best_step, 2)
        self.assertEqual(stopper.best_value, .795)
        self.assertEqual(stopper.reference, .8)
        self.assertEqual(stopper.bad_evaluations, 2)
        np.testing.assert_array_equal(stopper.best_w, [2])
        self.assertEqual(stopper.best_b, 2.5)

    def test_min_delta_exact_boundary_and_flat_patience(self):
        exact = r.EarlyStopper(1, .25)
        self.assertFalse(exact.observe(0, 1, np.array([0.]), 0))
        self.assertTrue(exact.observe(1, .75, np.array([1.]), 1))
        self.assertEqual(exact.best_step, 1)
        self.assertEqual(exact.reference, 1)
        flat = r.EarlyStopper(2, 0)
        flags = [flat.observe(i, 1, np.array([float(i)]), 0) for i in range(3)]
        self.assertEqual(flags, [False, False, True])
        self.assertEqual(flat.best_step, 0)  # Exact metric ties keep earliest.
        with self.assertRaises(ValueError):
            flat.observe(3, float("nan"), np.array([0.]), 0)

    def test_l2_runs_share_initialization_and_first_update(self):
        a = self.runs["fixed_no_l2"]["history"]
        b = self.runs["fixed_l2_001"]["history"]
        for step in (0, 1):
            self.assertEqual(a[step]["w"], b[step]["w"])
            self.assertEqual(a[step]["b"], b[step]["b"])
        self.assertNotEqual(a[2]["w"], b[2]["w"])
        self.assertEqual(len(a), len(b))
        self.assertEqual(a[0]["w"], [0.] * 5)

    def test_actual_overfitting_and_strong_penalty_failure(self):
        run = self.runs["fixed_no_l2"]
        self.assertLess(run["last"]["train_mse"], run["best"]["train_mse"])
        self.assertGreater(run["last"]["validation_mse"], run["best"]["validation_mse"])
        self.assertLess(self.runs["fixed_l2_001"]["last"]["validation_mse"],
                        run["last"]["validation_mse"])
        self.assertGreater(self.runs["early_strong_l2"]["best"]["validation_mse"],
                           self.runs["early_linear"]["best"]["validation_mse"])
        # These assertions describe this constructed dataset, not a universal theorem.

    def test_early_stopped_history_matches_fixed_prefix(self):
        for suffix in ("no_l2", "l2_001"):
            early = self.runs["early_" + suffix]
            fixed = self.runs["fixed_" + suffix]
            self.assertEqual(early["history"], fixed["history"][:len(early["history"])])
            self.assertEqual(early["stop_reason"], "patience")
            self.assertEqual(early["last"]["bad_evaluations"], 80)

    def test_best_last_restored_values_are_consistent(self):
        for run in self.suite["runs"]:
            observed = min(run["history"], key=lambda row: row["validation_mse"])
            self.assertEqual(run["best"], observed)
            self.assertEqual(run["last"], run["history"][-1])
            self.assertEqual(run["restored"]["w"], observed["w"])
            self.assertEqual(run["restored"]["b"], observed["b"])
            loss = r.mse_at_state(self.suite["data"]["validation"],
                                  run["features"], run["restored"])
            self.assertEqual(loss, run["best"]["validation_mse"])
            for row in run["history"]:
                self.assertAlmostEqual(row["objective"], row["train_mse"] + row["penalty"])

    def test_test_labels_do_not_affect_training_or_selection(self):
        changed_data = deepcopy(self.suite["data"])
        changed_data["test"]["y"] = [y + 1 for y in changed_data["test"]["y"]]
        changed = r.run_suite(changed_data)
        self.assertEqual(changed["runs"], self.suite["runs"])
        for key in ("selected_name", "selected_step", "selected_validation_mse"):
            self.assertEqual(changed["selection"][key], self.suite["selection"][key])
        self.assertNotEqual(changed["selection"]["test_mse"], self.suite["selection"]["test_mse"])

    def test_test_metric_is_evaluated_once_after_selection(self):
        events = []
        real_choice, real_metric = r.choose_candidate, r.mse_at_state
        def choice(runs):
            events.append("selection")
            return real_choice(runs)
        def metric(split, features, state):
            events.append(tuple(split["ids"]))
            return real_metric(split, features, state)
        with patch.object(r, "choose_candidate", side_effect=choice), patch.object(r, "mse_at_state", side_effect=metric):
            r.run_suite()
        self.assertEqual(events, ["selection", tuple(self.suite["data"]["test"]["ids"])])

    def test_known_generation_rule_and_record_ids(self):
        dataset = self.suite["data"]
        sets = []
        for split in dataset.values():
            np.testing.assert_allclose(split["y"], 2 + 1.5 * np.array(split["x"]) + split["noise"])
            sets.append(set(split["ids"]))
        self.assertFalse(sets[0] & sets[1] or sets[0] & sets[2] or sets[1] & sets[2])
        # IDs differ; equal x values intentionally do not imply iid sampling.
        self.assertEqual(dataset["validation"]["x"], dataset["test"]["x"])

    def test_reject_invalid_configs_and_shapes(self):
        for config in (r.Config("bad", l2=-1), r.Config("bad", learning_rate=0),
                       r.Config("bad", min_delta=-1), r.Config("bad", patience=0),
                       r.Config("bad", degree=True), r.Config("bad", max_steps=1.5),
                       r.Config("bad", l2=float("nan"))):
            with self.assertRaises(ValueError):
                config.validate()
        for values in ([], [[1, 2]], [float("inf")], [True], [1 + 2j]):
            with self.assertRaises(ValueError):
                r.vector(values, "values")
        with self.assertRaises(ValueError):
            r.objective_gradient([[1, 2]], [1, 2], [1, 1], 0, .1)
        with self.assertRaises(ValueError):
            r.objective_gradient([[float("nan")]], [1], [1], 0, .1)
        with self.assertRaises(ValueError):
            r.choose_candidate([])

    def test_save_six_histories_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory(prefix="regularization-check-") as temp:
            target = Path(temp) / "new"
            path = r.save_suite(self.suite, target)
            metadata = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(len(metadata["runs"]), 6)
            for run in metadata["runs"]:
                with (target / run["history_file"]).open(encoding="utf-8", newline="") as stream:
                    rows = list(csv.DictReader(stream))
                self.assertEqual(len(rows), run["history_rows"])
                self.assertEqual(int(rows[-1]["step"]), run["last"]["step"])
                self.assertEqual(json.loads(rows[-1]["w"]), run["last"]["w"])
            original = path.read_bytes()
            with self.assertRaises(FileExistsError):
                r.save_suite(self.suite, target)
            self.assertEqual(original, path.read_bytes())

    def test_default_cli_writes_no_result_files(self):
        with tempfile.TemporaryDirectory(prefix="regularization-cli-") as temp:
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(Path(r.__file__).resolve())],
                cwd=temp, capture_output=True, text=True, encoding="utf-8", check=True)
            self.assertIn('"selected_name": "early_l2_001"', result.stdout)
            self.assertEqual(list(Path(temp).iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)

