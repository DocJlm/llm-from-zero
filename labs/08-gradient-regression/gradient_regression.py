"""Deterministic, two-parameter regression on explicitly authored practice data."""

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np


# These times are authored teaching values, not collected learner measurements.
RECORDS = [
    {"id": "t1", "question_count": 1, "duration_minutes": 3, "split": "train"},
    {"id": "t2", "question_count": 2, "duration_minutes": 5, "split": "train"},
    {"id": "t3", "question_count": 4, "duration_minutes": 8, "split": "train"},
    {"id": "t4", "question_count": 5, "duration_minutes": 11, "split": "train"},
    {"id": "v1", "question_count": 3, "duration_minutes": 6, "split": "valid"},
    {"id": "v2", "question_count": 6, "duration_minutes": 12, "split": "valid"},
]


def finite_vector(values, name):
    array = np.asarray(values, dtype=np.float64)
    if array.ndim != 1 or array.size == 0 or not np.isfinite(array).all():
        raise ValueError(f"{name} 必须是非空的一维有限数数组")
    return array


def check_theta(values):
    theta = finite_vector(values, "参数")
    if theta.shape != (2,):
        raise ValueError("本模型只接受按 [w, b] 排列的两个参数")
    return theta


def check_data(x, y):
    x = finite_vector(x, "输入")
    y = finite_vector(y, "目标")
    if x.shape != y.shape:
        raise ValueError("输入与目标必须逐条对应，形状相同")
    return x, y


def split_arrays():
    arrays = []
    for split in ("train", "valid"):
        rows = [row for row in RECORDS if row["split"] == split]
        arrays.extend([
            np.array([row["question_count"] for row in rows], dtype=np.float64),
            np.array([row["duration_minutes"] for row in rows], dtype=np.float64),
        ])
    return tuple(arrays)


def regression_loss_and_gradient(theta, x, y):
    theta = check_theta(theta)
    x, y = check_data(x, y)
    w, b = theta
    # Arithmetic failure is reported rather than written as NaN/Infinity in a log.
    with np.errstate(over="raise", invalid="raise"):
        residual = w * x + b - y
        loss = float(np.mean(residual ** 2))
        g_prediction = (2.0 / x.size) * residual
        gradient = np.array([g_prediction @ x, g_prediction.sum()])
    if not math.isfinite(loss) or not np.isfinite(gradient).all():
        raise FloatingPointError("损失或梯度不是有限数，请检查数据尺度和步长")
    return loss, gradient


def central_gradient(function, theta, h=1e-5):
    theta = finite_vector(theta, "待校验参数")
    if not math.isfinite(h) or h <= 0:
        raise ValueError("差分步长必须是正的有限数")
    gradient = np.zeros_like(theta)
    for j in range(theta.size):
        plus, minus = theta.copy(), theta.copy()
        plus[j] += h
        minus[j] -= h
        if plus[j] == theta[j] or minus[j] == theta[j]:
            raise ValueError("差分步长太小，浮点参数没有改变")
        right, left = float(function(plus)), float(function(minus))
        if not math.isfinite(right) or not math.isfinite(left):
            raise ValueError("数值梯度检查要求两侧函数值有限")
        gradient[j] = (right - left) / (2 * h)
    if not np.isfinite(gradient).all():
        raise FloatingPointError("数值梯度不是有限数")
    return gradient


def branch_loss_and_gradient(x):
    """L=(x^2+3x)^2, with both contributions to x explicitly accumulated."""
    if not math.isfinite(x):
        raise ValueError("输入必须有限")
    a = x ** 2
    b = 3 * x
    s = a + b
    loss = s ** 2
    g_s = 2 * s
    g_x = 0.0
    g_x += g_s * 2 * x
    g_x += g_s * 3
    return loss, g_x


def fit(x, y, learning_rate=0.05, steps=600, initial=(0.0, 0.0)):
    """Only training data enter this function; history includes the initial state."""
    x, y = check_data(x, y)
    if not math.isfinite(learning_rate) or learning_rate <= 0:
        raise ValueError("学习率必须是正的有限数")
    if type(steps) is not int or steps < 0:
        raise ValueError("更新次数必须是非负整数")
    theta = check_theta(initial).copy()
    history = []
    for step in range(steps + 1):
        loss, gradient = regression_loss_and_gradient(theta, x, y)
        history.append({
            "step": step,
            "w": float(theta[0]),
            "b": float(theta[1]),
            "train_mse": loss,
        })
        if step == steps:
            break
        with np.errstate(over="raise", invalid="raise"):
            theta = theta - learning_rate * gradient
    return theta, history


def attach_validation(history, x_valid, y_valid):
    """Evaluate completed parameter states; do not select or alter any state."""
    result = []
    for row in history:
        valid_loss, _ = regression_loss_and_gradient(
            [row["w"], row["b"]], x_valid, y_valid
        )
        result.append({**row, "validation_mse": valid_loss})
    return result


def save_run(output_dir, history, metadata):
    output_dir = Path(output_dir)
    # A new directory keeps an earlier run from silently being overwritten.
    output_dir.mkdir(parents=True, exist_ok=False)
    with (output_dir / "history.csv").open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "step", "w", "b", "train_mse", "validation_mse"
        ])
        writer.writeheader()
        writer.writerows(history)
    with (output_dir / "run.json").open("x", encoding="utf-8") as handle:
        json.dump(metadata, handle, ensure_ascii=False, indent=2, allow_nan=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--learning-rate", type=float, default=0.05)
    parser.add_argument("--steps", type=int, default=600)
    parser.add_argument("--output-dir", type=Path,
                        help="可选：新目录，保存实际历史与数据/配置")
    args = parser.parse_args()
    x, y, x_valid, y_valid = split_arrays()
    try:
        theta, train_history = fit(x, y, args.learning_rate, args.steps)
        history = attach_validation(train_history, x_valid, y_valid)
        probe = np.array([0.7, -0.2])
        _, analytic = regression_loss_and_gradient(probe, x, y)
        numerical = central_gradient(
            lambda parameters: regression_loss_and_gradient(parameters, x, y)[0], probe
        )
        np.testing.assert_allclose(analytic, numerical, rtol=1e-6, atol=1e-8)
        A = np.column_stack([x, np.ones_like(x)])
        least_squares = np.linalg.lstsq(A, y, rcond=None)[0]
        baseline_valid = float(np.mean((y.mean() - y_valid) ** 2))
        metadata = {
            "data_origin": "authored teaching values; not collected learner records",
            "records": RECORDS,
            "configuration": {
                "learning_rate": args.learning_rate,
                "steps": args.steps,
                "initial_parameters": [0.0, 0.0],
                "parameter_order": ["w", "b"],
                "loss": "mean((w*x+b-y)**2)",
                "dtype": "float64",
            },
            "numpy_version": np.__version__,
            "final": history[-1],
            "least_squares_parameters": least_squares.tolist(),
            "baseline_validation_mse": baseline_valid,
            "gradient_check": {
                "parameters": probe.tolist(),
                "analytic": analytic.tolist(),
                "numerical": numerical.tolist(),
                "h": 1e-5,
            },
        }
        if args.output_dir is not None:
            save_run(args.output_dir, history, metadata)
    except (ValueError, FloatingPointError, OSError, AssertionError) as error:
        parser.error(str(error))

    print("step w b train_mse validation_mse")
    milestones = {0, 1, 10, 100, args.steps}
    for row in history:
        if row["step"] in milestones:
            print(row["step"], *(round(row[name], 6) for name in
                  ("w", "b", "train_mse", "validation_mse")))
    print("最小二乘参数：", least_squares)
    print("均值基线的验证 MSE：", baseline_valid)
    print("数值梯度检查：通过")
    print("分支例子的损失与导数：", branch_loss_and_gradient(2.0))
    if args.output_dir is not None:
        print("实际运行记录：", args.output_dir)


if __name__ == "__main__":
    main()
