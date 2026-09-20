"""NumPy CPU regression: real fixed-step and early-stopped training histories."""
from __future__ import annotations
import argparse
from dataclasses import asdict, dataclass
import csv
import hashlib
import json
import math
from numbers import Integral, Real
from pathlib import Path
import platform
import numpy as np

TRAIN_X = [1, 3, 5, 7, 9, 11]
TRAIN_NOISE = [1, -1.5, 2, -2, 1.5, -1]
VALID_X = [2, 4, 6, 8, 10]
VALID_NOISE = [0, 0, 0, 0, 0]
TEST_X = [2, 4, 6, 8, 10]
TEST_NOISE = [.3, -.2, .1, -.3, .2]


def vector(values, name):
    raw = np.asarray(values)
    if (raw.ndim != 1 or raw.size == 0 or
            not np.issubdtype(raw.dtype, np.number) or np.iscomplexobj(raw)):
        raise ValueError(f"{name} must be a nonempty real numeric vector")
    result = raw.astype(np.float64)
    if not np.isfinite(result).all():
        raise ValueError(f"{name} must be finite")
    return result


def make_split(name, x, noise):
    x = vector(x, "x")
    noise = vector(noise, "noise")
    if x.shape != noise.shape:
        raise ValueError("x and noise shapes differ")
    y = 2 + 1.5 * x + noise
    return {"ids": [f"{name}{i + 1}" for i in range(len(x))],
            "x": x.tolist(), "noise": noise.tolist(), "y": y.tolist()}


def data():
    return {"train": make_split("t", TRAIN_X, TRAIN_NOISE),
            "validation": make_split("v", VALID_X, VALID_NOISE),
            "test": make_split("e", TEST_X, TEST_NOISE)}


@dataclass(frozen=True)
class Features:
    center: float
    scale: float
    degree: int

    @classmethod
    def fit(cls, train_x, degree):
        if isinstance(degree, bool) or not isinstance(degree, Integral) or not 1 <= degree <= 12:
            raise ValueError("degree must be an integer in [1, 12]")
        x = vector(train_x, "train_x")
        center = float(x.mean())
        scale = float(np.max(np.abs(x - center)))
        if scale == 0:
            scale = 1.0
        return cls(center, scale, int(degree))

    def transform(self, x):
        x = vector(x, "x")
        u = (x - self.center) / self.scale
        return u[:, None] ** np.arange(1, self.degree + 1)


@dataclass(frozen=True)
class Config:
    name: str
    degree: int = 5
    l2: float = 0.0
    learning_rate: float = .05
    max_steps: int = 3000
    patience: int | None = None
    min_delta: float = 1e-5

    def validate(self):
        if isinstance(self.degree, bool) or not isinstance(self.degree, Integral) or not 1 <= self.degree <= 12:
            raise ValueError("degree must be an integer in [1, 12]")
        for name in ("l2", "learning_rate", "min_delta"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
        if self.l2 < 0 or self.learning_rate <= 0 or self.min_delta < 0:
            raise ValueError("l2/min_delta >= 0 and learning_rate > 0 required")
        if isinstance(self.max_steps, bool) or not isinstance(self.max_steps, Integral) or self.max_steps < 1:
            raise ValueError("max_steps must be a positive integer")
        if self.patience is not None and (
                isinstance(self.patience, bool) or not isinstance(self.patience, Integral) or self.patience < 1):
            raise ValueError("patience must be None or a positive integer")


def objective_gradient(X, y, w, b, l2):
    """Mean squared data loss + (l2/2)*sum(w**2); bias is NOT penalized."""
    X = np.asarray(X, dtype=np.float64)
    y, w = vector(y, "y"), vector(w, "w")
    if X.ndim != 2 or X.shape != (len(y), len(w)) or not np.isfinite(X).all():
        raise ValueError("X must be finite, with shape (len(y), len(w))")
    if not math.isfinite(b) or not math.isfinite(l2) or l2 < 0:
        raise ValueError("b/l2 must be finite and l2 nonnegative")
    residual = X @ w + b - y
    mse = float(np.mean(residual ** 2))
    penalty = .5 * l2 * float(w @ w)
    gradient_w = 2 * X.T @ residual / len(y) + l2 * w
    gradient_b = 2 * float(residual.mean())
    return mse + penalty, mse, penalty, gradient_w, gradient_b


class EarlyStopper:
    """Strict best snapshot; independent significant-improvement patience clock."""
    def __init__(self, patience, min_delta):
        self.patience = patience
        self.min_delta = min_delta
        self.best_value = math.inf
        self.best_step = None
        self.best_w = None
        self.best_b = None
        self.reference = math.inf
        self.bad_evaluations = 0

    def observe(self, step, value, w, b):
        if not math.isfinite(value):
            raise ValueError("validation metric must be finite")
        if value < self.best_value:
            self.best_value = value
            self.best_step = step
            self.best_w = w.copy()
            self.best_b = float(b)
        # First observation establishes the reference without consuming patience.
        if math.isinf(self.reference) or value < self.reference - self.min_delta:
            self.reference = value
            self.bad_evaluations = 0
        else:
            self.bad_evaluations += 1
        return self.patience is not None and self.bad_evaluations >= self.patience


def train(train_split, validation_split, config):
    """No test parameter: gradients use train only; stopping uses validation MSE."""
    config.validate()
    features = Features.fit(train_split["x"], config.degree)
    X = features.transform(train_split["x"])
    V = features.transform(validation_split["x"])
    y = vector(train_split["y"], "train_y")
    vy = vector(validation_split["y"], "validation_y")
    if len(y) != len(X) or len(vy) != len(V):
        raise ValueError("input/target lengths differ")
    w, b = np.zeros(config.degree, dtype=np.float64), 0.0
    stopper = EarlyStopper(config.patience, config.min_delta)
    history = []
    stop_reason = "max_steps"
    for step in range(config.max_steps + 1):
        objective, mse, penalty, gw, gb = objective_gradient(X, y, w, b, config.l2)
        validation_mse = float(np.mean((V @ w + b - vy) ** 2))
        if not np.isfinite([objective, mse, penalty, validation_mse, *gw, gb]).all():
            raise FloatingPointError("non-finite training values; check scaling/learning rate")
        stop = stopper.observe(step, validation_mse, w, b)
        history.append({
            "step": step, "train_mse": mse, "penalty": penalty,
            "objective": objective, "validation_mse": validation_mse,
            "weight_norm": float(np.linalg.norm(w)),
            "w": w.tolist(), "b": float(b),
            "best_step": stopper.best_step, "patience_reference": stopper.reference,
            "bad_evaluations": stopper.bad_evaluations,
        })
        if stop:
            stop_reason = "patience"
            break
        if step == config.max_steps:
            break
        w = w - config.learning_rate * gw
        b = b - config.learning_rate * gb
    best_step = stopper.best_step
    # w.copy() in observe avoids sharing a mutable live training array.
    assert best_step is not None and stopper.best_w is not None
    restored = {"step": best_step, "w": stopper.best_w.tolist(), "b": stopper.best_b}
    return {
        "config": asdict(config), "features": asdict(features), "history": history,
        "stop_reason": stop_reason,
        "best": dict(history[best_step]),
        "last": dict(history[-1]),
        "restored": restored,
    }


def mse_at_state(split, features, state):
    X = Features(**features).transform(split["x"])
    y = vector(split["y"], "y")
    return float(np.mean((X @ np.asarray(state["w"]) + state["b"] - y) ** 2))


def choose_candidate(runs):
    if not runs:
        raise ValueError("candidate set must not be empty")
    # Preserve declared order in an exact validation tie.
    return min(runs, key=lambda run: run["best"]["validation_mse"])


def configs():
    return [
        Config("fixed_no_l2", l2=0),
        Config("fixed_l2_001", l2=.01),
        Config("early_no_l2", l2=0, patience=80),
        Config("early_l2_001", l2=.01, patience=80),
        Config("early_linear", degree=1, l2=0, patience=80),
        Config("early_strong_l2", l2=1, patience=80),
    ]


def run_suite(dataset=None):
    dataset = data() if dataset is None else dataset
    runs = [train(dataset["train"], dataset["validation"], config) for config in configs()]
    candidates = [run for run in runs if run["config"]["patience"] is not None]
    selected = choose_candidate(candidates)
    # One test evaluation after candidate and checkpoint are fixed.
    test_mse = mse_at_state(dataset["test"], selected["features"], selected["restored"])
    return {
        "provenance": "Original constructed regression data; real CPU gradient-descent histories.",
        "formula": "y = 2 + 1.5*x + explicitly listed noise; targets measured in minutes",
        "environment": {"python": platform.python_version(), "numpy": np.__version__,
                        "dtype": "float64",
                        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        "data": dataset, "runs": runs,
        "selection": {
            "candidate_names": [r["config"]["name"] for r in candidates],
            "rule": "lowest observed validation MSE of early-stop runs; exact ties preserve candidate order",
            "selected_name": selected["config"]["name"],
            "selected_step": selected["restored"]["step"],
            "selected_validation_mse": selected["best"]["validation_mse"],
            "test_mse": test_mse,
            "test_evaluations": 1,
        },
    }


def save_suite(suite, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    metadata = {key: value for key, value in suite.items() if key != "runs"}
    metadata["runs"] = []
    for run in suite["runs"]:
        filename = run["config"]["name"] + ".csv"
        history = run["history"]
        with (directory / filename).open("x", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(history[0]))
            writer.writeheader()
            for row in history:
                writer.writerow({**row, "w": json.dumps(row["w"])})
        metadata["runs"].append({key: value for key, value in run.items() if key != "history"} | {
            "history_file": filename, "history_rows": len(history)})
    with (directory / "run.json").open("x", encoding="utf-8") as handle:
        json.dump(metadata, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    return directory / "run.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="save histories/data in a NEW directory")
    args = parser.parse_args()
    suite = run_suite()
    for run in suite["runs"]:
        print(json.dumps({
            "name": run["config"]["name"], "stop": run["stop_reason"],
            "best_step": run["best"]["step"], "last_step": run["last"]["step"],
            "best_validation_mse": run["best"]["validation_mse"],
            "last_validation_mse": run["last"]["validation_mse"],
            "last_train_mse": run["last"]["train_mse"],
        }, ensure_ascii=False))
    print(json.dumps(suite["selection"], ensure_ascii=False, indent=2))
    if args.output_dir is not None:
        print(f"Saved: {save_suite(suite, args.output_dir)}")


if __name__ == "__main__":
    main()

