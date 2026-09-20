"""Targeted CPU checks for split boundaries, metric definitions and holdout use."""
from copy import deepcopy
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import evaluation as e


class EvaluationChecks(unittest.TestCase):
    def test_hand_binary_counts(self):
        result = e.binary_metrics(e.HAND_TRUE, e.HAND_PREDICTED)
        self.assertEqual(result["matrix"], [[4, 1], [2, 3]])
        for key, expected in {"accuracy": .7, "precision": .75,
                              "recall": .6, "f1": 2 / 3}.items():
            self.assertAlmostEqual(result[key], expected)

    def test_no_positive_definitions(self):
        all_negative = e.binary_metrics([0, 0, 0], [0, 0, 0])
        self.assertEqual(all_negative["accuracy"], 1)
        for metric in ("precision", "recall", "f1"):
            self.assertIsNone(all_negative[metric])
        one_false = e.binary_metrics([0, 0, 0], [0, 0, 1])
        self.assertEqual(one_false["precision"], 0)
        self.assertIsNone(one_false["recall"])
        self.assertEqual(one_false["f1"], 0)
        missed = e.binary_metrics([1, 0], [0, 0])
        self.assertIsNone(missed["precision"])
        self.assertEqual(missed["recall"], 0)
        self.assertEqual(missed["f1"], 0)

    def test_reject_empty_mismatched_or_unknown_labels(self):
        for truth, guesses in [([], []), ([0], []), ([0], [0, 1]), ([0], [2])]:
            with self.subTest(truth=truth, guesses=guesses):
                with self.assertRaises(ValueError):
                    e.binary_metrics(truth, guesses)
        for labels in ([1.0], [True], [[1]], ["1"]):
            with self.assertRaises(ValueError):
                e.binary_metrics(labels, [1])

    def test_class_order_and_nonconsecutive_labels(self):
        self.assertEqual(e.confusion_matrix(e.HAND_TRUE, e.HAND_PREDICTED, (1, 0)),
                         [[3, 2], [1, 4]])
        self.assertEqual(e.confusion_matrix([7, 7, 3], [3, 7, 3], (3, 7)),
                         [[1, 0], [1, 1]])
        with self.assertRaises(ValueError):
            e.confusion_matrix([0], [0], (0, 0))
        with self.assertRaises(ValueError):
            e.confusion_matrix([0], [0], ())

    def test_multiclass_hand_averages(self):
        result = e.multiclass_metrics(e.MULTI_TRUE, e.MULTI_PREDICTED)
        self.assertEqual(result["matrix"], [[4, 1, 0], [1, 1, 0], [0, 1, 1]])
        self.assertAlmostEqual(result["macro"]["f1"], 28 / 45)
        self.assertAlmostEqual(result["weighted"]["f1"], 92 / 135)
        self.assertAlmostEqual(result["micro"]["f1"], 2 / 3)
        self.assertEqual([r["support"] for r in result["per_class"]], [5, 2, 2])
        # Macro F1 is not the F1 of the macro precision and recall.
        p, r = result["macro"]["precision"], result["macro"]["recall"]
        self.assertNotAlmostEqual(result["macro"]["f1"], 2 * p * r / (p + r))

    def test_declared_absent_class(self):
        base = e.multiclass_metrics(e.MULTI_TRUE, e.MULTI_PREDICTED)
        extra = e.multiclass_metrics(e.MULTI_TRUE, e.MULTI_PREDICTED, (0, 1, 2, 3))
        self.assertIsNone(extra["per_class"][-1]["f1"])
        self.assertAlmostEqual(extra["macro"]["f1"], 7 / 15)
        self.assertEqual(base["weighted"], extra["weighted"])
        self.assertEqual(base["micro"], extra["micro"])

    def test_micro_equals_accuracy_for_all_tiny_single_label_cases(self):
        sequences = list(itertools.product(range(3), repeat=3))
        for truth in sequences:
            for guesses in sequences:
                result = e.multiclass_metrics(truth, guesses)
                for key in ("precision", "recall", "f1"):
                    self.assertAlmostEqual(result["micro"][key], result["accuracy"])
        self.assertEqual(len(sequences) ** 2, 729)

    def test_validation_threshold_hand_values(self):
        chosen = e.choose_threshold(e.VALIDATION["probabilities"], e.VALIDATION["labels"])
        self.assertEqual(chosen["threshold"], .3)
        for result, expected in zip(chosen["validation_candidates"], (10 / 13, .6, .5)):
            self.assertAlmostEqual(result["f1"], expected)
        tied = e.choose_threshold([.9, .1], [1, 0], [.3, .5, .7])
        self.assertEqual(tied["threshold"], .7)
        undefined = e.choose_threshold([.1], [0], [.3, .7])
        self.assertEqual(undefined["threshold"], .7)
        self.assertIsNone(undefined["validation_candidates"][0]["f1"])

    def test_threshold_boundaries(self):
        self.assertEqual(e.predictions_at_threshold([0, .5, 1], .5), [0, 1, 1])
        self.assertEqual(e.predictions_at_threshold([0, 1], 0), [1, 1])
        self.assertEqual(e.predictions_at_threshold([0, 1], 1), [0, 1])
        for threshold in (-.01, 1.01, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                e.predictions_at_threshold([.5], threshold)

    def test_probability_validation(self):
        for values in ([], [float("nan")], [float("inf")], [-.1], [1.1], [[.5]], [True]):
            with self.assertRaises(ValueError):
                e.predictions_at_threshold(values, .5)
        with self.assertRaises(ValueError):
            e.choose_threshold([.5], [1], [])
        with self.assertRaises(ValueError):
            e.choose_threshold([.5], [1, 0])

    def test_test_labels_do_not_select_threshold(self):
        original = e.evaluate_holdout(
            e.VALIDATION["probabilities"], e.VALIDATION["labels"],
            e.TEST["probabilities"], e.TEST["labels"])
        changed = e.evaluate_holdout(
            e.VALIDATION["probabilities"], e.VALIDATION["labels"],
            e.TEST["probabilities"], [0] * 6)
        self.assertEqual(original["threshold"], changed["threshold"])
        self.assertEqual(original["validation_candidates"], changed["validation_candidates"])
        self.assertNotEqual(original["test"], changed["test"])
        self.assertAlmostEqual(original["test"]["f1"], 4 / 7)

    def test_test_scoring_happens_once_after_validation_candidates(self):
        calls = []
        real_metrics = e.binary_metrics

        def record(truth, predicted):
            calls.append(len(truth))
            return real_metrics(truth, predicted)

        with patch.object(e, "binary_metrics", side_effect=record):
            e.evaluate_holdout(e.VALIDATION["probabilities"], e.VALIDATION["labels"],
                               e.TEST["probabilities"], e.TEST["labels"])
        self.assertEqual(calls, [10, 10, 10, 6])

    def test_calibration_endpoint_and_empty_bins(self):
        result = e.calibration_bins([0, .5, 1], [0, 1, 1])
        self.assertEqual([r["count"] for r in result], [1, 2])
        self.assertEqual(result[1]["mean_probability"], .75)
        self.assertEqual(result[1]["positive_frequency"], 1)
        empty = e.calibration_bins([.8] * 10, [1] * 8 + [0] * 2)
        self.assertEqual(empty[0]["count"], 0)
        self.assertIsNone(empty[0]["mean_probability"])
        self.assertIsNone(empty[0]["positive_frequency"])
        self.assertAlmostEqual(empty[1]["mean_probability"], .8)
        self.assertEqual(empty[1]["positive_frequency"], .8)

    def test_calibration_rejects_bad_edges_and_labels(self):
        for edges in ((0, 0, 1), (0, .8, .5, 1), (.1, 1), (0, .9), (0,), ()):
            with self.assertRaises(ValueError):
                e.calibration_bins([.8], [1], edges)
        for labels in ([], [1, 0], [2], [1.0]):
            with self.assertRaises(ValueError):
                e.calibration_bins([.8], labels)

    def test_document_groups_are_disjoint(self):
        training = [r for r in e.DOCUMENTS if r["doc"] in ("A", "B")]
        validation = [r for r in e.DOCUMENTS if r["doc"] in ("C", "D")]
        self.assertTrue(e.assert_group_disjoint(training, validation))
        self.assertEqual(len(training), len(validation))
        for row in validation:
            with self.assertRaises(ValueError):
                e.assert_group_disjoint(training + [row], validation)

    def test_paragraph_lookup_shortcut_is_real(self):
        result = e.split_experiment()
        paragraph, document = result["paragraph"], result["document"]
        self.assertEqual(paragraph["train_ids"], ["B2", "D1", "A2", "C2"])
        self.assertEqual(paragraph["metrics"]["accuracy"], 1)
        self.assertEqual(document["metrics"]["accuracy"], .5)
        self.assertEqual(document["fallback"], 0)
        self.assertEqual(set(paragraph["train_documents"]),
                         set(paragraph["validation_documents"]))
        with self.assertRaises(ValueError):
            e.assert_group_disjoint(
                [r for r in e.DOCUMENTS if r["id"] in paragraph["train_ids"]],
                [r for r in e.DOCUMENTS if r["id"] in paragraph["validation_ids"]])

    def test_duplicate_checker_scope(self):
        training = [{"id": "A1", "text": "用 Python 读取文件。"}]
        validation = [
            {"id": "X1", "text": "用 python  读取文件。"},
            {"id": "X2", "text": "请读取这个文件。"},
        ]
        self.assertEqual(e.duplicate_pairs(training, validation), [("A1", "X1")])

    def test_preprocessing_uses_only_training_statistics(self):
        train = [1, 2, 3]
        scaler = e.ScalarStandardizer.fit(train)
        expected = deepcopy(scaler)
        first = scaler.transform([100])
        second = scaler.transform([-100])
        self.assertEqual(scaler, expected)
        self.assertEqual(scaler.mean, 2)
        self.assertAlmostEqual(scaler.scale, math.sqrt(2 / 3))
        self.assertNotEqual(first, second)
        self.assertEqual(e.ScalarStandardizer.fit(train + [100]).mean, 26.5)
        self.assertAlmostEqual(sum(scaler.transform(train)), 0)
        constant = e.ScalarStandardizer.fit([3, 3])
        self.assertEqual(constant.scale, 1)
        self.assertEqual(constant.transform([3, 4]), [0, 1])

    def test_preprocessing_rejects_bad_values(self):
        for values in ([], [float("nan")], [float("inf")], [[2]], [True]):
            with self.assertRaises(ValueError):
                e.ScalarStandardizer.fit(values)

    def test_report_is_deterministic_and_contains_raw_inputs(self):
        first, second = e.make_report(), e.make_report()
        self.assertEqual(first, second)
        self.assertEqual(first["documents"], e.DOCUMENTS)
        self.assertEqual(first["holdout"]["validation_data"], e.VALIDATION)
        self.assertEqual(first["holdout"]["test_data"], e.TEST)
        self.assertEqual(first["config"]["thresholds"], [.3, .5, .7])
        self.assertEqual(len(first["config"]["script_sha256"]), 64)
        json.dumps(first, allow_nan=False)

    def test_persistence_refuses_existing_directory(self):
        with tempfile.TemporaryDirectory(prefix="llm-evaluation-check-") as temp:
            directory = Path(temp) / "new-run"
            report = e.make_report()
            path = e.save_report(report, directory)
            original = path.read_bytes()
            self.assertEqual(json.loads(original), report)
            with self.assertRaises(FileExistsError):
                e.save_report({"wrong": True}, directory)
            self.assertEqual(path.read_bytes(), original)

    def test_default_cli_writes_no_result_files(self):
        with tempfile.TemporaryDirectory(prefix="llm-evaluation-cli-") as temp:
            command = [sys.executable, "-X", "utf8", str(Path(e.__file__).resolve())]
            result = subprocess.run(command, cwd=temp, capture_output=True,
                                    text=True, encoding="utf-8", check=True)
            summary = json.loads(result.stdout)
            self.assertEqual(summary["selected_threshold"], .3)
            self.assertEqual(list(Path(temp).iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)

