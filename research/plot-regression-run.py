"""Plot the persisted lab08 CPU run; never invent or interpolate training steps."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--font", default="C:/Windows/Fonts/msyh.ttc")
args = parser.parse_args()
font = FontProperties(fname=args.font)
plt.rcParams.update({"font.family": font.get_name(), "font.size": 13,
                     "axes.unicode_minus": False, "savefig.facecolor": "#ffffff"})
run = ROOT / "research/reading/math-foundations-gradients-run-20260919"
metadata = json.loads((run / "run.json").read_text(encoding="utf-8"))
with (run / "history.csv").open(encoding="utf-8", newline="") as handle:
    rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(handle)]
assert len(rows) == metadata["configuration"]["steps"] + 1
for split, loss_name in (("train", "train_mse"), ("valid", "validation_mse")):
    records = [r for r in metadata["records"] if r["split"] == split]
    x = np.array([r["question_count"] for r in records])
    y = np.array([r["duration_minutes"] for r in records])
    for row in rows:
        np.testing.assert_allclose(row[loss_name], np.mean((row["w"] * x + row["b"] - y) ** 2),
                                   rtol=1e-12, atol=1e-12)

out = ROOT / "docs/public/images/math"
out.mkdir(parents=True, exist_ok=True)
fig, ax = plt.subplots(figsize=(6.2, 4.7), constrained_layout=True)
step = [r["step"] for r in rows]
ax.plot(step, [r["train_mse"] for r in rows], color="#176b63", lw=2.4, label="训练：4 条记录")
ax.plot(step, [r["validation_mse"] for r in rows], color="#b35427", lw=2.4, ls="--", label="验证：2 条记录")
ax.set_yscale("log")
ax.set(xlabel="已完成的参数更新次数", ylabel="MSE（分钟²，对数刻度）", xlim=(0, 600),
       title="同一条直线，在两组记录上分别算误差")
ax.set_yticks([0.1, 1, 10, 100], ["0.1", "1", "10", "100"])
ax.grid(alpha=.2)
ax.legend(loc="upper right", frameon=False)
ax.annotate("验证 0.3825", (600, rows[-1]["validation_mse"]), xytext=(-118, 14), textcoords="offset points", color="#a34620")
ax.annotate("训练 0.1625", (600, rows[-1]["train_mse"]), xytext=(-118, -23), textcoords="offset points", color="#176b63")
fig.savefig(out / "regression-real-history.png", dpi=180)
plt.close(fig)

fig, ax = plt.subplots(figsize=(6.2, 4.7), constrained_layout=True)
for split, label, marker, color in (("train", "训练记录", "o", "#176b63"), ("valid", "验证记录", "x", "#b35427")):
    records = [r for r in metadata["records"] if r["split"] == split]
    ax.scatter([r["question_count"] for r in records], [r["duration_minutes"] for r in records],
               s=72, marker=marker, color=color, label=label, zorder=3)
positions = np.array([0.5, 6.5])
ax.plot(positions, rows[-1]["w"] * positions + rows[-1]["b"], color="#176b63", lw=2,
        label="第 600 步的预测直线")
train_mean = np.mean([r["duration_minutes"] for r in metadata["records"] if r["split"] == "train"])
ax.axhline(train_mean, color="#777b89", ls=":", label="训练目标均值基线：6.75")
ax.set(xlabel="题数", ylabel="分钟数", xlim=(.5, 6.5), ylim=(0, 15),
       title="直线只用训练记录拟合")
ax.set_xticks(range(1, 7))
ax.grid(alpha=.2)
ax.legend(loc="upper left", frameon=False, fontsize=11)
fig.savefig(out / "regression-fit-and-holdout.png", dpi=180)
plt.close(fig)
print("Plotted 601 saved states and 6 authored records; checked every saved MSE.")
