"""Tiny, deterministic evaluation examples; standard library only.

All texts, labels and scores are original teaching data. Scores are hand chosen,
not outputs from a trained model. No files are written without --output-dir.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import math
from numbers import Integral, Real
from pathlib import Path
import platform
import random

DOCUMENTS = [
    {"id": "A1", "doc": "A", "text": "训练会更新模型参数。", "label": 0},
    {"id": "A2", "doc": "A", "text": "推理使用已经学到的参数。", "label": 0},
    {"id": "B1", "doc": "B", "text": "用 Python 读取练习文件。", "label": 1},
    {"id": "B2", "doc": "B", "text": "用 with 打开文件后会自动关闭。", "label": 1},
    {"id": "C1", "doc": "C", "text": "把统计练习的代码放进函数。", "label": 1},
    {"id": "C2", "doc": "C", "text": "调用函数得到练习总数。", "label": 1},
    {"id": "D1", "doc": "D", "text": "一个 token 不一定是一个汉字。", "label": 0},
    {"id": "D2", "doc": "D", "text": "分词器决定怎样把文字切成 token。", "label": 0},
]
VALIDATION = {
    "ids": [f"v{i}" for i in range(1, 11)],
    "probabilities": [.9, .8, .7, .6, .55, .45, .4, .3, .2, .1],
    "labels": [1, 1, 0, 1, 0, 1, 1, 0, 0, 0],
}
TEST = {
    "ids": [f"e{i}" for i in range(1, 7)],
    "probabilities": [.85, .65, .5, .35, .25, .05],
    "labels": [1, 0, 1, 0, 1, 0],
}
THRESHOLDS = (.3, .5, .7)
HAND_TRUE = [1, 1, 1, 1, 1, 0, 0, 0, 0, 0]
HAND_PREDICTED = [1, 1, 1, 0, 0, 1, 0, 0, 0, 0]
MULTI_TRUE = [0, 0, 0, 0, 0, 1, 1, 2, 2]
MULTI_PREDICTED = [0, 0, 0, 0, 1, 0, 1, 1, 2]


def integer_labels(values, name="labels"):
    values = list(values)
    if not values:
        raise ValueError(f"{name} must not be empty")
    if any(isinstance(v, bool) or not isinstance(v, Integral) for v in values):
        raise ValueError(f"{name} must contain integers, not booleans or floats")
    return [int(v) for v in values]


def finite_numbers(values, name="values"):
    values = list(values)
    if not values:
        raise ValueError(f"{name} must not be empty")
    if any(isinstance(v, bool) or not isinstance(v, Real) for v in values):
        raise ValueError(f"{name} must contain real numbers")
    values = [float(v) for v in values]
    if not all(math.isfinite(v) for v in values):
        raise ValueError(f"{name} must be finite")
    return values


def probabilities(values):
    values = finite_numbers(values, "probabilities")
    if any(p < 0 or p > 1 for p in values):
        raise ValueError("probabilities must be in [0, 1]")
    return values


def class_order(classes):
    classes = integer_labels(classes, "classes")
    if len(set(classes)) != len(classes):
        raise ValueError("classes must not repeat")
    return classes


def confusion_matrix(y_true, y_pred, classes=(0, 1)):
    """Rows are true labels, columns predictions; classes fixes BOTH orders."""
    classes = class_order(classes)
    truth = integer_labels(y_true, "y_true")
    predicted = integer_labels(y_pred, "y_pred")
    if len(truth) != len(predicted):
        raise ValueError("true and predicted lengths differ")
    index = {label: i for i, label in enumerate(classes)}
    if any(v not in index for v in truth + predicted):
        raise ValueError("a label is outside the declared classes")
    matrix = [[0] * len(classes) for _ in classes]
    for actual, guess in zip(truth, predicted):
        matrix[index[actual]][index[guess]] += 1
    return matrix


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def per_class_counts(matrix, index):
    tp = matrix[index][index]
    support = sum(matrix[index])
    predicted_positive = sum(row[index] for row in matrix)
    fp, fn = predicted_positive - tp, support - tp
    return {
        "tp": tp, "fp": fp, "fn": fn, "support": support,
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    }


def binary_metrics(y_true, y_pred):
    matrix = confusion_matrix(y_true, y_pred, (0, 1))
    tn, fp = matrix[0]
    fn, tp = matrix[1]
    return {
        "matrix": matrix, "tn": tn, "fp": fp, "fn": fn, "tp": tp,
        "accuracy": (tn + tp) / (tn + fp + fn + tp),
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    }


def multiclass_metrics(y_true, y_pred, classes=(0, 1, 2)):
    classes = class_order(classes)
    matrix = confusion_matrix(y_true, y_pred, classes)
    rows = [{"label": label, **per_class_counts(matrix, i)}
            for i, label in enumerate(classes)]
    total = sum(row["support"] for row in rows)
    macro, weighted, micro = {}, {}, {}
    for key in ("precision", "recall", "f1"):
        # Keep None in per-class results, disclose zero convention in averages.
        scores = [0.0 if row[key] is None else row[key] for row in rows]
        macro[key] = sum(scores) / len(rows)
        weighted[key] = sum(s * row["support"]
                            for s, row in zip(scores, rows)) / total
    tp = sum(row["tp"] for row in rows)
    fp = sum(row["fp"] for row in rows)
    fn = sum(row["fn"] for row in rows)
    micro.update(precision=ratio(tp, tp + fp), recall=ratio(tp, tp + fn),
                 f1=ratio(2 * tp, 2 * tp + fp + fn))
    return {
        "classes": classes, "matrix": matrix, "per_class": rows,
        "accuracy": tp / total, "macro": macro, "micro": micro,
        "weighted": weighted, "averaging_undefined_value": 0,
    }


def predictions_at_threshold(scores, threshold):
    scores = probabilities(scores)
    threshold = finite_numbers([threshold], "threshold")[0]
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be in [0, 1]")
    return [int(p >= threshold) for p in scores]


def choose_threshold(validation_scores, validation_labels, thresholds=THRESHOLDS):
    """Select validation F1, undefined -> 0; ties choose larger threshold."""
    scores = probabilities(validation_scores)
    labels = integer_labels(validation_labels)
    candidates = probabilities(thresholds)
    results = []
    for threshold in sorted(set(candidates)):
        metrics = binary_metrics(labels, predictions_at_threshold(scores, threshold))
        results.append({"threshold": threshold, **metrics})
    selected = max(results, key=lambda r: (
        0.0 if r["f1"] is None else r["f1"], r["threshold"]))
    return {"threshold": selected["threshold"], "validation_candidates": results}


def evaluate_holdout(validation_scores, validation_labels,
                     test_scores, test_labels, thresholds=THRESHOLDS):
    # Threshold selection has no test inputs. Test is evaluated once afterwards.
    selection = choose_threshold(validation_scores, validation_labels, thresholds)
    frozen = selection["threshold"]
    test_metrics = binary_metrics(
        test_labels, predictions_at_threshold(test_scores, frozen))
    return {**selection, "test": test_metrics}


def calibration_bins(scores, labels, edges=(0.0, .5, 1.0)):
    scores = probabilities(scores)
    labels = integer_labels(labels)
    if len(scores) != len(labels) or any(y not in (0, 1) for y in labels):
        raise ValueError("binary labels must match the probability vector")
    edges = finite_numbers(edges, "edges")
    if len(edges) < 2 or edges[0] != 0 or edges[-1] != 1:
        raise ValueError("edges must start at 0 and end at 1")
    if any(left >= right for left, right in zip(edges, edges[1:])):
        raise ValueError("edges must increase strictly")
    result = []
    for i, (left, right) in enumerate(zip(edges, edges[1:])):
        indices = [j for j, p in enumerate(scores)
                   if left <= p < right or
                   (i == len(edges) - 2 and p == right)]
        result.append({
            "left": left, "right": right, "right_inclusive": i == len(edges) - 2,
            "count": len(indices),
            "mean_probability": ratio(math.fsum(scores[j] for j in indices), len(indices)),
            "positive_frequency": ratio(sum(labels[j] for j in indices), len(indices)),
        })
    return result


def normalized_text(text):
    """Only remove whitespace/case differences; NOT semantic deduplication."""
    return "".join(text.casefold().split())


def duplicate_pairs(train, validation):
    pairs = []
    for left in train:
        for right in validation:
            if normalized_text(left["text"]) == normalized_text(right["text"]):
                pairs.append((left["id"], right["id"]))
    return pairs


def assert_group_disjoint(train, validation, key="doc"):
    overlap = {r[key] for r in train} & {r[key] for r in validation}
    if overlap:
        raise ValueError(f"overlapping {key} groups: {sorted(overlap)}")
    return True


def lookup_fit(train):
    if not train:
        raise ValueError("training rows must not be empty")
    labels = integer_labels([r["label"] for r in train])
    counts = Counter(labels)
    fallback = min(counts, key=lambda label: (-counts[label], label))
    grouped = {}
    for row in train:
        grouped.setdefault(row["doc"], []).append(row["label"])
    mapping = {}
    for doc, values in grouped.items():
        votes = Counter(values)
        mapping[doc] = min(votes, key=lambda label: (-votes[label], label))
    return mapping, fallback


def lookup_evaluate(train, validation):
    mapping, fallback = lookup_fit(train)
    guesses = [mapping.get(row["doc"], fallback) for row in validation]
    metrics = binary_metrics([r["label"] for r in validation], guesses)
    return {"train_ids": [r["id"] for r in train],
            "validation_ids": [r["id"] for r in validation],
            "train_documents": sorted({r["doc"] for r in train}),
            "validation_documents": sorted({r["doc"] for r in validation}),
            "mapping": mapping, "fallback": fallback,
            "predictions": guesses, "metrics": metrics}


def split_experiment():
    shuffled = DOCUMENTS.copy()
    random.Random(1).shuffle(shuffled)
    paragraph_train, paragraph_validation = shuffled[:4], shuffled[4:]
    document_train = [r for r in DOCUMENTS if r["doc"] in ("A", "B")]
    document_validation = [r for r in DOCUMENTS if r["doc"] in ("C", "D")]
    assert_group_disjoint(document_train, document_validation)
    return {
        "seed": 1,
        "paragraph": lookup_evaluate(paragraph_train, paragraph_validation),
        "document": lookup_evaluate(document_train, document_validation),
    }


@dataclass(frozen=True)
class ScalarStandardizer:
    mean: float
    scale: float

    @classmethod
    def fit(cls, train_values):
        values = finite_numbers(train_values, "train_values")
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        if not math.isfinite(mean) or not math.isfinite(variance):
            raise ValueError("non-finite statistics; rescale inputs")
        return cls(mean, math.sqrt(variance) if variance > 0 else 1.0)

    def transform(self, values):
        return [(x - self.mean) / self.scale
                for x in finite_numbers(values)]


def make_report():
    scaler = ScalarStandardizer.fit([1, 2, 3])
    evaluation = evaluate_holdout(
        VALIDATION["probabilities"], VALIDATION["labels"],
        TEST["probabilities"], TEST["labels"])
    return {
        "schema_version": 1,
        "provenance": "Original constructed teaching texts/labels/probabilities; no trained model scores.",
        "config": {"seed": 1, "thresholds": list(THRESHOLDS),
                   "positive_label": 1, "decision": "p >= threshold",
                   "selection": "validation F1; undefined->0; ties choose larger threshold",
                   "python": platform.python_version(),
                   "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        "documents": DOCUMENTS, "splits": split_experiment(),
        "preprocessing": {
            "train": [1, 2, 3], "validation": [100],
            "mean": scaler.mean, "scale": scaler.scale,
            "train_transformed": scaler.transform([1, 2, 3]),
            "validation_transformed": scaler.transform([100]),
            "leaky_mean": ScalarStandardizer.fit([1, 2, 3, 100]).mean,
        },
        "hand_binary": {"labels": HAND_TRUE, "predictions": HAND_PREDICTED,
                        "metrics": binary_metrics(HAND_TRUE, HAND_PREDICTED)},
        "multiclass": {"labels": MULTI_TRUE, "predictions": MULTI_PREDICTED,
                      "metrics": multiclass_metrics(MULTI_TRUE, MULTI_PREDICTED)},
        "holdout": {"validation_data": VALIDATION, "test_data": TEST, **evaluation},
        "calibration": {"probabilities": [.8] * 10, "labels": [1] * 8 + [0] * 2,
                        "bins": calibration_bins([.8] * 10, [1] * 8 + [0] * 2)},
    }


def save_report(report, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    with (directory / "report.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    return directory / "report.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path,
                        help="create a NEW directory and save raw data/config/results")
    args = parser.parse_args()
    report = make_report()
    summary = {
        "paragraph_split_accuracy": report["splits"]["paragraph"]["metrics"]["accuracy"],
        "document_split_accuracy": report["splits"]["document"]["metrics"]["accuracy"],
        "binary_hand_metrics": report["hand_binary"]["metrics"],
        "multiclass_macro_f1": report["multiclass"]["metrics"]["macro"]["f1"],
        "multiclass_micro_f1": report["multiclass"]["metrics"]["micro"]["f1"],
        "multiclass_weighted_f1": report["multiclass"]["metrics"]["weighted"]["f1"],
        "selected_threshold": report["holdout"]["threshold"],
        "test_metrics": report["holdout"]["test"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False))
    if args.output_dir is not None:
        print(f"Saved: {save_report(report, args.output_dir)}")


if __name__ == "__main__":
    main()
