"""Draw original and hidden XOR coordinates from the saved lab12 calculation."""
import argparse
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Polygon

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("report", type=Path)
parser.add_argument("--font", default="C:/Windows/Fonts/msyh.ttc")
args = parser.parse_args()
report = json.loads(args.report.read_text(encoding="utf-8"))
assert report["environment"]["script_sha256"] == hashlib.sha256(
    (ROOT / "labs/12-torch-basics/torch_basics.py").read_bytes()).hexdigest()
data = report["xor"]
assert data["training_performed"] is False
assert data["points"] == [[0, 0], [1, 0], [0, 1], [1, 1]]
parameters = data["parameters"]
for i, point in enumerate(data["points"]):
    before = [sum(point[k] * parameters["W1"][k][j] for k in range(2)) + parameters["b1"][j]
              for j in range(2)]
    hidden = [max(0, value) for value in before]
    score = sum(hidden[j] * parameters["W2"][j][0] for j in range(2)) + parameters["b2"][0]
    assert before == data["before_relu"][i] and hidden == data["hidden"][i]
    assert score == data["logits"][i]
    assert int(score >= 0) == data["predicted"][i] == int(point[0] != point[1])
assert data["hidden"] == [[0, 0], [1, 0], [0, 1], [0, 0]]

font = FontProperties(fname=args.font)
plt.rcParams.update({"font.family": font.get_name(), "font.size": 13,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.facecolor": "white"})
fig, axes = plt.subplots(2, 1, figsize=(5.8, 9.4), constrained_layout=True)
colors = {0: "#176b63", 1: "#ad4d24"}
for ax in axes:
    ax.set(xlim=(-.22, 1.25), ylim=(-.24, 1.25), xticks=(0, .5, 1), yticks=(0, .5, 1))
    ax.set_aspect("equal")
    ax.grid(alpha=.18)
axes[0].set_title("原始输入：要分开对角的两类点", loc="left", fontsize=14)
axes[0].set_xlabel("读者标记 $x_1$")
axes[0].set_ylabel("资料标记 $x_2$")
for point, label, offset in zip(data["points"], data["predicted"], ((10, 10), (-16, 13), (12, -28), (-16, -28))):
    axes[0].scatter(*point, color=colors[label], s=110, marker="o" if label == 0 else "^", zorder=4)
    axes[0].annotate(f"y = {label}", point, xytext=offset, textcoords="offset points",
                     ha="left" if point[0] == 0 else "right", color=colors[label])
axes[1].set_title("隐藏表示：一条线就能分开", loc="left", fontsize=14)
axes[1].set_xlabel(r"$h_1 = \mathrm{ReLU}(x_1 - x_2)$")
axes[1].set_ylabel(r"$h_2 = \mathrm{ReLU}(x_2 - x_1)$")
axes[1].add_patch(Polygon([[0, 0], [.5, 0], [0, .5]], color="#e4f1ed", zorder=0))
axes[1].plot([0, .5], [.5, 0], color="#56636c", ls="--", lw=1.6)
axes[1].annotate(r"$h_1 + h_2 = 0.5$", (.25, .25), xytext=(.46, .52), fontsize=12,
                 arrowprops={"arrowstyle": "-", "color": "#56636c"})
for point, label in (([0, 0], 0), ([1, 0], 1), ([0, 1], 1)):
    axes[1].scatter(*point, color=colors[label], s=110, marker="o" if label == 0 else "^", zorder=4)
axes[1].annotate("两条 y = 0 的记录\n都落在 (0, 0)", (0, 0), xytext=(.40, .82),
                 fontsize=11, color=colors[0],
                 arrowprops={"arrowstyle": "->", "color": colors[0], "lw": 1})
axes[1].annotate("y = 1", (1, 0), xytext=(-14, 13), textcoords="offset points", ha="right", color=colors[1])
axes[1].annotate("y = 1", (0, 1), xytext=(12, -24), textcoords="offset points", color=colors[1])
target = ROOT / "docs/public/images/neural-networks/xor-hidden-coordinates.png"
target.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(target, dpi=180)
plt.close(fig)
print("Verified all four hand-specified parameter calculations and drew their coordinates. No training result implied.")
