"""Draw the fixed n=16 paper calculation; no measured memory or model calls."""
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[1]
SVG = ROOT / "docs/public/images/training-systems/recompute-segments.svg"
PNG = ROOT / "research/reading/training-systems-recompute-figure.png"
FONT_PATH = Path("C:/Windows/Fonts/msyh.ttc")
if not FONT_PATH.is_file():
    raise RuntimeError("The fixed Microsoft YaHei font is required for this figure.")

n = 16
segments = [1, 2, 4, 8, 16]
entrances = segments[:]
local = [n // k for k in segments]
totals = [a + b for a, b in zip(entrances, local)]
if any(n % k for k in segments) or totals != [17, 10, 8, 10, 17]:
    raise ValueError("The fixed chapter calculation changed.")

FONT = FontProperties(fname=FONT_PATH)
COLORS = {"background": "#fffdfa", "entry": "#176b62", "local": "#c89b5a",
          "ink": "#344240", "muted": "#565d57", "grid": "#e4e8e0"}
plt.rcParams.update({"svg.fonttype": "path", "svg.hashsalt": "llm0-recompute-segments-v1",
                     "axes.unicode_minus": False, "font.size": 13})
fig, ax = plt.subplots(figsize=(6.4, 7.0), dpi=160)
fig.patch.set_facecolor(COLORS["background"])
ax.set_facecolor(COLORS["background"])
fig.subplots_adjust(left=.14, right=.97, top=.79, bottom=.23)

positions = list(range(len(segments)))
first = ax.bar(positions, entrances, width=.58, color=COLORS["entry"],
               edgecolor="none", zorder=3, label="段入口  k")
second = ax.bar(positions, local, bottom=entrances, width=.58, color=COLORS["local"],
                edgecolor="none", zorder=3, label="当前段  n/k")
number_labels = []
total_labels = []
for index, (a, b, total) in enumerate(zip(entrances, local, totals)):
    number_labels.append(ax.text(index, a / 2, str(a), ha="center", va="center",
                                 fontproperties=FONT, fontsize=13, color="white", zorder=4))
    number_labels.append(ax.text(index, a + b / 2, str(b), ha="center", va="center",
                                 fontproperties=FONT, fontsize=13, color="#30271a", zorder=4))
    total_labels.append(ax.text(index, total + .42, str(total), ha="center", va="bottom",
                                fontproperties=FONT, fontsize=16, weight="bold",
                                color=COLORS["ink"], zorder=4))

ax.set_xlim(-.62, 4.62)
ax.set_ylim(0, 19)
ax.set_xticks(positions, [str(k) for k in segments])
ax.set_yticks([0, 4, 8, 12, 16])
ax.tick_params(axis="both", labelsize=14, length=0, pad=7, colors=COLORS["ink"])
ax.set_xlabel("段数 k", fontproperties=FONT, fontsize=16, labelpad=10, color=COLORS["ink"])
ax.set_ylabel("费用 / s", fontproperties=FONT, fontsize=15, labelpad=10, color=COLORS["ink"])
ax.yaxis.grid(True, color=COLORS["grid"], linewidth=.8, zorder=0)
ax.set_axisbelow(True)
for name in ("top", "right", "left"):
    ax.spines[name].set_visible(False)
ax.spines["bottom"].set_color("#aeb7ac")

fig.text(.075, .958, "16层的分段费用", fontproperties=FONT, fontsize=22,
         color=COLORS["ink"], va="top")
fig.text(.075, .904, "简化中间数据费用，以 s 为单位", fontproperties=FONT,
         fontsize=14, color=COLORS["muted"], va="top")
fig.legend(handles=[first, second], loc="upper left", bbox_to_anchor=(.063, .86),
           ncol=2, prop=FontProperties(fname=FONT_PATH, size=14), frameon=False,
           handlelength=1.2, columnspacing=1.7, labelcolor=COLORS["ink"])
fig.text(.075, .099, "柱内为两项费用，柱顶为合计。", fontproperties=FONT,
         fontsize=13, color=COLORS["muted"])
fig.text(.075, .058, "等大小链式假设；不含参数等状态。", fontproperties=FONT,
         fontsize=13, color=COLORS["muted"])
fig.text(.075, .019, "纸面算例，不是内存实测。", fontproperties=FONT,
         fontsize=13, color=COLORS["ink"])

# Check text geometry after rendering; this is layout validation, not a model test.
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
for index in range(len(segments)):
    for bar, label in ((first[index], number_labels[2 * index]),
                       (second[index], number_labels[2 * index + 1])):
        bounds = bar.get_window_extent(renderer)
        text_bounds = label.get_window_extent(renderer)
        if not (bounds.x0 <= text_bounds.x0 <= text_bounds.x1 <= bounds.x1
                and bounds.y0 <= text_bounds.y0 <= text_bounds.y1 <= bounds.y1):
            raise ValueError("A component label does not fit within its bar.")
for left, right in zip(total_labels, total_labels[1:]):
    if left.get_window_extent(renderer).overlaps(right.get_window_extent(renderer)):
        raise ValueError("Adjacent totals overlap.")

SVG.parent.mkdir(parents=True, exist_ok=True)
PNG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(SVG, metadata={"Date": None, "Title": "16层的分段费用：纸面算例",
    "Description": "简化中间数据费用，以s为单位；不是内存实测。n=16，k=1/2/4/8/16，"
                   "段入口k与当前段n/k堆叠，合计17/10/8/10/17。不含参数等状态。"})
SVG.write_text("\n".join(line.rstrip() for line in SVG.read_text(encoding="utf-8").splitlines()) + "\n",
               encoding="utf-8", newline="\n")
fig.savefig(PNG)
plt.close(fig)
print(json.dumps({"kind": "fixed_paper_calculation", "n": n, "k": segments,
    "entry": entrances, "local": local, "totals": totals,
    "matplotlib": matplotlib.__version__, "font": str(FONT_PATH),
    "svg_sha256": hashlib.sha256(SVG.read_bytes()).hexdigest(),
    "png_sha256": hashlib.sha256(PNG.read_bytes()).hexdigest(),
    "component_labels_fit_bars": True, "adjacent_totals_overlap": False}, ensure_ascii=False))
