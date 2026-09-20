"""Draw the chapter's hypothetical Roofline, never measured hardware data."""
from pathlib import Path
import json
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/public/images/training-systems"
OUT.mkdir(parents=True, exist_ok=True)
font = FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
plt.rcParams.update({"svg.fonttype": "path", "svg.hashsalt": "llm-from-zero-roofline-v1",
                     "axes.unicode_minus": False, "font.size": 13})
fig, ax = plt.subplots(figsize=(6.8, 4.9), layout="constrained")
fig.set_facecolor("#ffffff")
ax.set_facecolor("#ffffff")
intensities = [10 ** (-.3 + i * 2.3 / 240) for i in range(241)]
peak_tflops_s = 2.0
bandwidth_tbytes_s = .1
roof = [min(peak_tflops_s, bandwidth_tbytes_s * x) for x in intensities]
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(.5, 100)
ax.set_ylim(.04, 4)
ax.plot(intensities, roof, color="#176b62", linewidth=3.2)
ax.axvline(20, color="#9daca8", linewidth=1.2, linestyle=(0, (4, 4)))
ax.set_xticks([1, 2, 5, 10, 20, 50, 100], labels=["1", "2", "5", "10", "20", "50", "100"])
ax.set_yticks([.05, .1, .2, .5, 1, 2], labels=["0.05", "0.1", "0.2", "0.5", "1", "2"])
ax.minorticks_off()
ax.grid(which="major", color="#e4e8e6", linewidth=.7)
ax.set_axisbelow(True)
for name in ["top", "right"]:
    ax.spines[name].set_visible(False)
for name in ["left", "bottom"]:
    ax.spines[name].set_color("#9daca8")
ax.set_xlabel("运算强度 I（FLOP/byte）", fontproperties=font, fontsize=15, labelpad=9)
ax.set_ylabel("速率屋顶（TFLOP/s）", fontproperties=font, fontsize=15, labelpad=9)
ax.set_title("同一段工作，两条资源上界", fontproperties=font, fontsize=18, loc="left", pad=22)
ax.text(.01, 1.025, "假想条件：P = 2 TFLOP/s，B = 100 GB/s", transform=ax.transAxes,
        fontproperties=font, fontsize=12, color="#46524f")
ax.scatter([2, 20], [.2, 2], facecolors="white", edgecolors="#a34b24", s=90, linewidths=2, zorder=4)
ax.annotate("原流量\nI = 2，屋顶 0.2", (2, .2), xytext=(1.0, .58),
            fontproperties=font, fontsize=13, color="#813c1f",
            arrowprops={"arrowstyle": "-", "color": "#a34b24", "linewidth": 1.2})
ax.annotate("流量减至 1/10\nI = 20，屋顶 2", (20, 2), xytext=(22, .55),
            fontproperties=font, fontsize=13, color="#813c1f",
            arrowprops={"arrowstyle": "-", "color": "#a34b24", "linewidth": 1.2})
ax.text(1.05, .067, "搬运上界更低", fontproperties=font, fontsize=13, color="#176b62")
ax.text(22, .075, "计算上界更低", fontproperties=font, fontsize=13, color="#176b62")
fig.text(.5, -.04, "空心点是公式算出的屋顶，不是实测速度。两个坐标轴均为对数刻度。",
         ha="center", fontproperties=font, fontsize=12, color="#46524f")
svg = OUT / "roofline-hypothetical.svg"
fig.savefig(svg, bbox_inches="tight", metadata={"Date": None,
    "Description": "Hypothetical Roofline: P=2 TFLOP/s, B=100 GB/s. I=2 has roof .2; I=20 has roof 2. No measurements."})
svg.write_text("\n".join(line.rstrip() for line in svg.read_text(encoding="utf-8").splitlines()) + "\n",
               encoding="utf-8", newline="\n")
preview = ROOT / "research/reading/training-systems-roofline-figure.png"
fig.savefig(preview, dpi=150, bbox_inches="tight")
plt.close(fig)
assert math.isclose(bandwidth_tbytes_s * 2, .2)
assert math.isclose(peak_tflops_s / bandwidth_tbytes_s, 20)
print(json.dumps({"svg": str(svg), "preview": str(preview), "kind": "hypothetical_formula_plot"}, ensure_ascii=False))
