"""Tiny authored text classification with explicit keyword features and stable losses."""

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np


CLASS_NAMES = ["概念", "数学", "代码"]
KEYWORDS = [("什么", "解释", "含义"), ("计算", "概率", "矩阵"), ("代码", "python", "报错")]
RECORDS = [
    {"id": "t1", "text": "解释 token 的含义", "label": 0, "split": "train"},
    {"id": "t2", "text": "什么是训练", "label": 0, "split": "train"},
    {"id": "t3", "text": "解释矩阵的含义", "label": 0, "split": "train"},
    {"id": "t4", "text": "计算两个概率的和", "label": 1, "split": "train"},
    {"id": "t5", "text": "计算矩阵乘积", "label": 1, "split": "train"},
    {"id": "t6", "text": "请计算结果并解释步骤", "label": 1, "split": "train"},
    {"id": "t7", "text": "给我 Python 代码", "label": 2, "split": "train"},
    {"id": "t8", "text": "这段代码报错了", "label": 2, "split": "train"},
    {"id": "t9", "text": "用代码计算概率", "label": 2, "split": "train"},
    {"id": "v1", "text": "这个 token 有什么含义", "label": 0, "split": "valid"},
    {"id": "v2", "text": "请解释怎么计算概率", "label": 1, "split": "valid"},
    {"id": "v3", "text": "请用 Python 解释这段代码", "label": 2, "split": "valid"},
]


def features(texts):
    rows = []
    for text in texts:
        if not isinstance(text, str):
            raise ValueError("文本必须是字符串")
        lowered = text.lower()
        rows.append([sum(word in lowered for word in group) for group in KEYWORDS])
    if not rows:
        raise ValueError("文本批次不能为空")
    return np.asarray(rows, dtype=np.float64)


def dataset(split, mode):
    rows = [r for r in RECORDS if r["split"] == split]
    x = features([r["text"] for r in rows])
    y = np.array([r["label"] for r in rows], dtype=np.int64)
    if mode == "binary":
        y = (y == 2).astype(np.int64)
    elif mode != "multiclass":
        raise ValueError("未知模式")
    return x, y


def finite_array(values, ndim, name):
    array = np.asarray(values, dtype=np.float64)
    if array.ndim != ndim or array.size == 0 or not np.isfinite(array).all():
        raise ValueError(f"{name} 必须是非空、{ndim} 维、有限实数数组")
    return array


def labels_array(values, n, classes):
    labels = np.asarray(values)
    if labels.shape != (n,) or not np.issubdtype(labels.dtype, np.integer):
        raise ValueError("标签必须是形状 (样本数,) 的整数数组")
    if (labels < 0).any() or (labels >= classes).any():
        raise ValueError("标签超出类别范围")
    # Range is checked before casting, so uint64 values cannot wrap into valid ids.
    # Binary arithmetic 1-2*y must use a signed dtype.
    return labels.astype(np.int64, copy=False)


def reduction_factor(reduction, n):
    if reduction == "mean":
        return 1.0 / n
    if reduction == "sum":
        return 1.0
    raise ValueError("reduction 只支持 mean 或 sum")


def stable_sigmoid(values):
    z = np.asarray(values, dtype=np.float64)
    if z.size == 0 or not np.isfinite(z).all():
        raise ValueError("logit 必须是非空有限数")
    result = np.empty_like(z)
    nonnegative = z >= 0
    # Index before evaluating exp: np.where would evaluate both expressions.
    with np.errstate(under="ignore"):
        result[nonnegative] = 1.0 / (1.0 + np.exp(-z[nonnegative]))
        exp_z = np.exp(z[~nonnegative])
        result[~nonnegative] = exp_z / (1.0 + exp_z)
    return result


def binary_logits_loss(z, labels, reduction="mean"):
    z = finite_array(z, 1, "二分类 logit")
    y = labels_array(labels, z.size, 2)
    scale = reduction_factor(reduction, z.size)
    probabilities = stable_sigmoid(z)
    # For hard 0/1 labels this equals logaddexp(0,z)-y*z, without
    # subtracting two nearly equal large numbers when y=1 and z is large.
    sign = 1 - 2 * y
    with np.errstate(over="raise", invalid="raise"):
        per_sample = np.logaddexp(0.0, sign * z)
        loss = float(per_sample.sum() * scale)
    gradient = sign * stable_sigmoid(sign * z) * scale
    if not math.isfinite(loss):
        raise FloatingPointError("损失超出有限浮点数范围")
    return loss, gradient, probabilities


def multiclass_logits_loss(z, labels, reduction="mean"):
    z = finite_array(z, 2, "多分类 logit")
    n, classes = z.shape
    if classes < 2:
        raise ValueError("多分类至少需要两个类别")
    y = labels_array(labels, n, classes)
    scale = reduction_factor(reduction, n)
    with np.errstate(over="raise", invalid="raise", under="ignore"):
        shifted = z - z.max(axis=1, keepdims=True)
        exp_shifted = np.exp(shifted)
        normalizer = exp_shifted.sum(axis=1, keepdims=True)
        log_normalizer = np.log(normalizer)
        probabilities = exp_shifted / normalizer
        per_sample = log_normalizer[:, 0] - shifted[np.arange(n), y]
        loss = float(per_sample.sum() * scale)
    gradient = probabilities.copy()
    gradient[np.arange(n), y] -= 1
    gradient *= scale
    if not math.isfinite(loss):
        raise FloatingPointError("损失超出有限浮点数范围")
    return loss, gradient, probabilities


def model_loss_gradient(mode, theta, x, y, reduction="mean"):
    x = finite_array(x, 2, "特征")
    theta = finite_array(theta, 1, "参数")
    d = x.shape[1]
    if mode == "binary":
        if theta.shape != (d + 1,):
            raise ValueError("二分类参数应为 d 个权重和 1 个偏置")
        w, b = theta[:d], theta[d]
        with np.errstate(over="raise", invalid="raise"):
            z = x @ w + b
        loss, dz, probabilities = binary_logits_loss(z, y, reduction)
        gradient = np.concatenate([x.T @ dz, [dz.sum()]])
    elif mode == "multiclass":
        classes = len(CLASS_NAMES)
        if theta.shape != (d * classes + classes,):
            raise ValueError("多分类参数数量不匹配 W 和 b 的形状")
        w = theta[:d * classes].reshape(d, classes)
        b = theta[d * classes:]
        with np.errstate(over="raise", invalid="raise"):
            z = x @ w + b
        loss, dz, probabilities = multiclass_logits_loss(z, y, reduction)
        gradient = np.concatenate([(x.T @ dz).ravel(), dz.sum(axis=0)])
    else:
        raise ValueError("未知模式")
    if not np.isfinite(gradient).all():
        raise FloatingPointError("梯度不是有限数")
    return loss, gradient, probabilities


def predicted_labels(mode, probabilities):
    if mode == "binary":
        return (probabilities >= 0.5).astype(np.int64)
    return probabilities.argmax(axis=1)


def fit(mode, x, y, steps=400, learning_rate=0.3):
    x = finite_array(x, 2, "特征")
    if type(steps) is not int or steps < 0:
        raise ValueError("步数必须是非负整数")
    if not math.isfinite(learning_rate) or learning_rate <= 0:
        raise ValueError("学习率必须是正的有限数")
    if mode not in ("binary", "multiclass"):
        raise ValueError("未知模式")
    size = x.shape[1] + 1 if mode == "binary" else (x.shape[1] + 1) * 3
    theta = np.zeros(size, dtype=np.float64)
    history = []
    for step in range(steps + 1):
        loss, gradient, probabilities = model_loss_gradient(mode, theta, x, y)
        accuracy = float(np.mean(predicted_labels(mode, probabilities) == y))
        history.append({
            "step": step, "train_loss": loss, "train_accuracy": accuracy,
            "parameters": theta.tolist(),
        })
        if step == steps:
            break
        with np.errstate(over="raise", invalid="raise"):
            theta = theta - learning_rate * gradient
    return theta, history


def evaluate_history(mode, history, x, y):
    result = []
    for row in history:
        loss, _, probabilities = model_loss_gradient(mode, row["parameters"], x, y)
        result.append({
            **row,
            "validation_loss": loss,
            "validation_accuracy": float(np.mean(predicted_labels(mode, probabilities) == y)),
        })
    return result


def central_gradient(function, theta, h=1e-5):
    theta = finite_array(theta, 1, "差分参数")
    if not math.isfinite(h) or h <= 0:
        raise ValueError("步长必须是正的有限数")
    result = np.zeros_like(theta)
    for j in range(theta.size):
        plus, minus = theta.copy(), theta.copy()
        plus[j] += h
        minus[j] -= h
        if plus[j] == theta[j] or minus[j] == theta[j]:
            raise ValueError("步长太小，没有改变参数")
        right, left = float(function(plus)), float(function(minus))
        if not math.isfinite(right) or not math.isfinite(left):
            raise ValueError("函数值必须有限")
        result[j] = (right - left) / (2 * h)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["binary", "multiclass"], default="binary")
    parser.add_argument("--steps", type=int, default=400)
    parser.add_argument("--learning-rate", type=float, default=0.3)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    try:
        x, y = dataset("train", args.mode)
        xv, yv = dataset("valid", args.mode)
        theta, train_history = fit(args.mode, x, y, args.steps, args.learning_rate)
        history = evaluate_history(args.mode, train_history, xv, yv)
        probe = np.linspace(-0.2, 0.3, theta.size)
        _, analytic, _ = model_loss_gradient(args.mode, probe, x, y)
        numerical = central_gradient(
            lambda t: model_loss_gradient(args.mode, t, x, y)[0], probe
        )
        np.testing.assert_allclose(analytic, numerical, rtol=1e-6, atol=1e-8)
        _, _, valid_probabilities = model_loss_gradient(args.mode, theta, xv, yv)
        if args.mode == "binary":
            prior = float(y.mean())
            baseline_loss = float(np.mean(-yv * math.log(prior) -
                                         (1-yv) * math.log1p(-prior)))
            baseline_accuracy = float(np.mean(yv == int(prior >= 0.5)))
        else:
            prior = np.bincount(y, minlength=3) / len(y)
            baseline_loss = float(np.mean(-np.log(prior[yv])))
            baseline_accuracy = float(np.mean(yv == prior.argmax()))
        metadata = {
            "data_origin": "authored texts and labels; not a language-understanding benchmark",
            "records": RECORDS,
            "class_names": CLASS_NAMES,
            "keywords": KEYWORDS,
            "feature_rule": "lowercase then count distinct listed substrings present in each group",
            "configuration": {
                "mode": args.mode, "steps": args.steps, "learning_rate": args.learning_rate,
                "initial": "all zeros", "dtype": "float64", "reduction": "mean",
                "parameter_layout": "binary: w[d],b; multiclass: row-major W[d,3],b[3]",
                "binary_positive_class": "代码 (original label 2)",
                "threshold": "binary p>=0.5; multiclass argmax, first index wins ties",
            },
            "numpy_version": np.__version__,
            "final": history[-1],
            "validation_probabilities": valid_probabilities.tolist(),
            "baseline": {"validation_loss": baseline_loss, "validation_accuracy": baseline_accuracy},
            "gradient_check": {
                "theta": probe.tolist(), "analytic": analytic.tolist(),
                "numerical": numerical.tolist(), "h": 1e-5,
            },
        }
        if args.output_dir is not None:
            args.output_dir.mkdir(parents=True, exist_ok=False)
            with (args.output_dir / "history.csv").open("x", encoding="utf-8", newline="") as handle:
                fields = ["step", "train_loss", "train_accuracy",
                          "validation_loss", "validation_accuracy", "parameters"]
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                for row in history:
                    writer.writerow({**row, "parameters": json.dumps(row["parameters"])})
            with (args.output_dir / "run.json").open("x", encoding="utf-8") as handle:
                json.dump(metadata, handle, ensure_ascii=False, indent=2, allow_nan=False)
    except (ValueError, FloatingPointError, OSError, AssertionError) as error:
        parser.error(str(error))
    print("mode:", args.mode, "X:", x.shape, "y:", y.shape)
    print("step train_loss train_accuracy validation_loss validation_accuracy")
    for row in history:
        if row["step"] in {0, 1, 10, 100, args.steps}:
            print(row["step"], *(round(row[name], 6) for name in
                  ("train_loss", "train_accuracy", "validation_loss", "validation_accuracy")))
    print("验证概率：", np.round(valid_probabilities, 6))
    print("训练类别频率基线：", round(baseline_loss, 6), round(baseline_accuracy, 6))
    print("数值梯度检查：通过")
    if args.output_dir is not None:
        print("实际运行记录：", args.output_dir)


if __name__ == "__main__":
    main()
