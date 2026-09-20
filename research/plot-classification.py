"""Plot an exact sigmoid illustration and independently verify a saved lab09 run."""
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
out = ROOT / "docs/public/images/math"
out.mkdir(parents=True, exist_ok=True)

# Deterministic formula illustration. These are not a trained model's outputs.
z = np.linspace(-6, 6, 241)
p = 1 / (1 + np.exp(-z))
fig, axes = plt.subplots(2, 1, figsize=(6.2, 7.0), constrained_layout=True, sharex=True)
axes[0].plot(z, p, color="#176b63", lw=2.4)
axes[0].scatter([0], [0.5], color="#176b63", zorder=3)
axes[0].annotate("分数 0 → 概率 0.5", (0, .5), xytext=(-138, 34),
                 textcoords="offset points", arrowprops={"arrowstyle": "->", "color": "#555"})
axes[0].set(title="同一个分数，先算概率，再按真实标签算损失", ylabel="代码类的预测概率", ylim=(-.03, 1.03))
axes[1].plot(z, np.logaddexp(0, -z), color="#176b63", lw=2.4, label="真实标签是代码：y = 1")
axes[1].plot(z, np.logaddexp(0, z), color="#b35427", lw=2.4, ls="--", label="真实标签非代码：y = 0")
axes[1].scatter([0], [np.log(2)], color="#596172", zorder=3)
axes[1].set(xlabel="模型分数 z（logit）", ylabel="单条交叉熵（自然对数）", ylim=(-.1, 6.3))
axes[1].legend(frameon=False, fontsize=11, loc="upper center")
for ax in axes:
    ax.set_xlim(-6, 6)
    ax.set_xticks([-6, -3, 0, 3, 6])
    ax.grid(alpha=.2)
fig.savefig(out / "sigmoid-and-label-loss.png", dpi=180)
plt.close(fig)

run = ROOT / "research/reading/math-foundations-classification-multiclass-run-20260919"
metadata = json.loads((run / "run.json").read_text(encoding="utf-8"))
with (run / "history.csv").open(encoding="utf-8", newline="") as handle:
    rows = [{k: json.loads(v) if k == "parameters" else float(v)
             for k, v in row.items()} for row in csv.DictReader(handle)]
assert metadata["configuration"]["mode"] == "multiclass"
assert len(rows) == metadata["configuration"]["steps"] + 1 == 401
for i, row in enumerate(rows):
    assert row["step"] == i
for split, prefix in (("train", "train"), ("valid", "validation")):
    records = [r for r in metadata["records"] if r["split"] == split]
    x = np.array([[sum(word in r["text"].lower() for word in group)
                   for group in metadata["keywords"]] for r in records], dtype=float)
    y = np.array([r["label"] for r in records])
    for row in rows:
        theta = np.array(row["parameters"])
        logits = x @ theta[:9].reshape(3, 3) + theta[9:]
        shifted = logits - logits.max(axis=1, keepdims=True)
        log_p = shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))
        loss = -log_p[np.arange(len(y)), y].mean()
        accuracy = (logits.argmax(axis=1) == y).mean()
        np.testing.assert_allclose(row[prefix + "_loss"], loss, rtol=1e-12, atol=1e-12)
        np.testing.assert_equal(row[prefix + "_accuracy"], accuracy)

steps = [r["step"] for r in rows]
fig, axes = plt.subplots(2, 1, figsize=(6.2, 7.0), constrained_layout=True, sharex=True)
for name, label, color, style in (("train_loss", "训练：9 条", "#176b63", "-"),
                                  ("validation_loss", "验证：3 条", "#b35427", "--")):
    axes[0].plot(steps, [r[name] for r in rows], label=label, color=color, ls=style, lw=2.4)
axes[0].set(title="分对类别之后，交叉熵仍会变化", ylabel="平均交叉熵（自然对数）", ylim=(0, 1.2))
axes[0].legend(frameon=False)
axes[1].step(steps, [r["validation_accuracy"] for r in rows], where="post", color="#b35427", lw=2.4)
axes[1].scatter([0, 1], [rows[0]["validation_accuracy"], rows[1]["validation_accuracy"]], color="#b35427", s=32, zorder=3)
axes[1].annotate("第 1 步起，3 条全分对\n后续仍在调整预测概率", (1, 1), xytext=(80, -73),
                 textcoords="offset points", fontsize=11,
                 arrowprops={"arrowstyle": "->", "color": "#555"})
axes[1].set(xlabel="已完成的参数更新次数", ylabel="这 3 条验证记录的准确率", ylim=(0, 1.08))
axes[1].set_yticks([0, 1/3, 2/3, 1], ["0 / 3", "1 / 3", "2 / 3", "3 / 3"])
for ax in axes:
    ax.set_xlim(-5, 405)
    ax.set_xticks([0, 100, 200, 300, 400])
    ax.grid(alpha=.2)
fig.savefig(out / "classification-real-history.png", dpi=180)
plt.close(fig)
print("Plotted sigmoid/loss formulas and 401 saved multiclass states; independently checked all train/validation losses and accuracies.")
