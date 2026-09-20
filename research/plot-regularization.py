"""Verify saved lab11 states independently, then draw its actual loss curves."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("run_dir", type=Path)
parser.add_argument("--font", default="C:/Windows/Fonts/msyh.ttc")
args = parser.parse_args()
meta = json.loads((args.run_dir / "run.json").read_text(encoding="utf-8"))
assert meta["environment"]["script_sha256"] == hashlib.sha256(
    (ROOT / "labs/11-regularization/regularization.py").read_bytes()).hexdigest()


def close(a, b):
    assert math.isclose(a, b, rel_tol=2e-10, abs_tol=2e-11), (a, b)


def matrix(split, features):
    return [[((x - features["center"]) / features["scale"]) ** power
             for power in range(1, features["degree"] + 1)]
            for x in split["x"]]


def residuals(X, y, w, b):
    return [math.fsum(a * c for a, c in zip(row, w)) + b - target
            for row, target in zip(X, y)]


runs = {}
checked = 0
for entry in meta["runs"]:
    config, features = entry["config"], entry["features"]
    train, valid = meta["data"]["train"], meta["data"]["validation"]
    close(features["center"], math.fsum(train["x"]) / len(train["x"]))
    close(features["scale"], max(abs(x - features["center"]) for x in train["x"]))
    X, V = matrix(train, features), matrix(valid, features)
    with (args.run_dir / entry["history_file"]).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == entry["history_rows"]
    best_value = reference = math.inf
    best_step = bad = 0
    previous = None
    for step, raw in enumerate(rows):
        row = {key: json.loads(value) if key == "w" else float(value)
               for key, value in raw.items()}
        assert row["step"] == step
        w, b = row["w"], row["b"]
        assert len(w) == features["degree"]
        residual = residuals(X, train["y"], w, b)
        train_mse = math.fsum(e * e for e in residual) / len(residual)
        val_residual = residuals(V, valid["y"], w, b)
        valid_mse = math.fsum(e * e for e in val_residual) / len(val_residual)
        squared_norm = math.fsum(value * value for value in w)
        penalty = config["l2"] * squared_norm / 2
        for key, value in (("train_mse", train_mse), ("validation_mse", valid_mse),
                           ("penalty", penalty), ("objective", train_mse + penalty),
                           ("weight_norm", math.sqrt(squared_norm))):
            close(row[key], value)
        if step == 0:
            assert w == [0.] * features["degree"] and b == 0
        else:
            old_residual = residuals(X, train["y"], previous["w"], previous["b"])
            for j in range(len(w)):
                gradient = 2 * math.fsum(x[j] * e for x, e in zip(X, old_residual)) / len(X)
                gradient += config["l2"] * previous["w"][j]
                close(w[j], previous["w"][j] - config["learning_rate"] * gradient)
            close(b, previous["b"] - config["learning_rate"] * 2 * math.fsum(old_residual) / len(X))
        # Use recorded float64 values for exact comparisons at a stopping boundary.
        if row["validation_mse"] < best_value:
            best_value, best_step = row["validation_mse"], step
        if row["validation_mse"] < reference - config["min_delta"]:
            reference, bad = row["validation_mse"], 0
        else:
            bad += 1
        assert row["best_step"] == best_step and row["bad_evaluations"] == bad
        close(row["patience_reference"], reference)
        if config["patience"] is not None:
            assert (bad >= config["patience"]) == (step == len(rows) - 1)
        rows[step] = row
        previous = row
        checked += 1
    assert entry["best"]["step"] == best_step == entry["restored"]["step"]
    assert entry["restored"]["w"] == rows[best_step]["w"]
    assert entry["restored"]["b"] == rows[best_step]["b"]
    runs[config["name"]] = {"rows": rows, "meta": entry}

for suffix in ("no_l2", "l2_001"):
    short, long = runs["early_" + suffix]["rows"], runs["fixed_" + suffix]["rows"]
    assert short == long[:len(short)]
for step in (0, 1):
    a, b = runs["fixed_no_l2"]["rows"][step], runs["fixed_l2_001"]["rows"][step]
    assert a["w"] == b["w"] and a["b"] == b["b"]
selection = meta["selection"]
winner = min(selection["candidate_names"], key=lambda name: runs[name]["meta"]["best"]["validation_mse"])
assert winner == selection["selected_name"]
selected = runs[winner]["meta"]
errors = residuals(matrix(meta["data"]["test"], selected["features"]),
                   meta["data"]["test"]["y"], selected["restored"]["w"], selected["restored"]["b"])
close(math.fsum(e * e for e in errors) / len(errors), selection["test_mse"])

font = FontProperties(fname=args.font)
plt.rcParams.update({"font.family": font.get_name(), "font.size": 12,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.facecolor": "white"})
output = ROOT / "docs/public/images/math"
output.mkdir(parents=True, exist_ok=True)
colors = ("#ad4d24", "#176b63")
labels = ("无 L2", "L2 = 0.01")
fig, axes = plt.subplots(2, 1, figsize=(6.5, 8.5), sharex=True, constrained_layout=True)
for name, color, label in zip(("fixed_no_l2", "fixed_l2_001"), colors, labels):
    rows = runs[name]["rows"]
    steps = [row["step"] for row in rows]
    for ax, metric in zip(axes, ("train_mse", "validation_mse")):
        ax.plot(steps, [row[metric] for row in rows], color=color, label=label, lw=2)
    best = runs[name]["meta"]["best"]
    axes[1].scatter(best["step"], best["validation_mse"], color=color, s=42, zorder=4)
axes[0].set_title("训练误差：两条曲线都还在下降", loc="left", fontsize=14)
axes[1].set_title("验证误差：下降后又升高", loc="left", fontsize=14)
for ax in axes:
    ax.set_yscale("log")
    ax.set_ylabel("MSE（分钟²，对数刻度）")
    ax.set_xlim(0, 3000)
    ax.grid(True, which="major", alpha=.22)
    ax.legend(frameon=False)
axes[1].set_xlabel("已完成的参数更新次数")
axes[1].annotate("无 L2：322 步最低", xy=(322, .006195319), xytext=(850, .012),
                 fontsize=11, color=colors[0], arrowprops={"arrowstyle": "-", "color": colors[0]})
axes[1].annotate("L2 = 0.01：400 步最低", xy=(400, .004344915), xytext=(850, .002),
                 fontsize=11, color=colors[1], arrowprops={"arrowstyle": "-", "color": colors[1]})
axes[1].set_ylim(.001, 200)
fig.savefig(output / "regularization-losses.png", dpi=180)
plt.close(fig)

fig, ax = plt.subplots(figsize=(6.5, 5.5), constrained_layout=True)
for name, color, label in zip(("early_no_l2", "early_l2_001"), colors, labels):
    rows, entry = runs[name]["rows"], runs[name]["meta"]
    ax.plot([r["step"] for r in rows], [r["validation_mse"] for r in rows], color=color, lw=2, label=label)
    best, last = entry["best"], entry["last"]
    ax.scatter(best["step"], best["validation_mse"], color=color, s=60, zorder=4)
    ax.scatter(last["step"], last["validation_mse"], marker="x", color=color, s=85, lw=2, zorder=4)
    ax.annotate(f"恢复 {best['step']} 步", xy=(best["step"], best["validation_mse"]),
                xytext=(-25, -25), textcoords="offset points", fontsize=11, color=color)
    ax.annotate(f"停止 {last['step']} 步", xy=(last["step"], last["validation_mse"]),
                xytext=(-70, 18), textcoords="offset points", fontsize=11, color=color)
ax.set(xlim=(250, 520), ylim=(0, .045), xlabel="已完成的参数更新次数", ylabel="验证 MSE（分钟²）")
ax.set_title("停止计算时，恢复先前保存的较好参数", loc="left", fontsize=14)
ax.legend(frameon=False, loc="upper right")
ax.grid(alpha=.22)
fig.savefig(output / "early-stopping-checkpoints.png", dpi=180)
plt.close(fig)

print(json.dumps({"checked_rows": checked, "histories": len(runs), "selected": winner,
                  "checked": "all losses, every gradient update, patience state, snapshots, candidate selection and test MSE",
                  "plots": ["regularization-losses.png", "early-stopping-checkpoints.png"]}, ensure_ascii=False))
