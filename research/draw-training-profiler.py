"""Plot saved CPU events only; never import Torch or generate timing samples."""
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "labs/67-training-profiling/results/trace-recovery-v1/report.json"
EXPECTED = {
    "4b5afd7680331bd71e18df8ede6c2188f6ee97ee817aa6d16264bf63057bd387",  # experiment archive
    "29482cb313b25cafb83a55f54a03ee0b3c712a07e56847a0a5222929ca59b14c",  # reader copy
}
raw = SOURCE.read_bytes()
actual = hashlib.sha256(raw).hexdigest()
if actual not in EXPECTED:
    raise ValueError("fixed trace report changed")
events = json.loads(raw)["shapes"]["T4"]["diagnostic"]["events"]
parent = events[1]
children = [events[i] for i in parent["cpu_child_indices"]]
if parent["key"] != "update" or [e["key"] for e in children] != ["zero_grad", "forward", "loss", "backward", "optimizer"]:
    raise ValueError("unexpected recorded interval")
font_path = Path("C:/Windows/Fonts/msyh.ttc")
if not font_path.exists():
    raise RuntimeError("choose an installed CJK font before rendering")
font = FontProperties(fname=font_path)
plt.rcParams.update({"svg.hashsalt": "llm0-profiler-t4", "font.size": 10})
fig, ax = plt.subplots(figsize=(7.4, 4.0), dpi=160)
fig.patch.set_facecolor("#fffdfa")
ax.set_facecolor("#fffdfa")
colors = ["#d8d7d3", "#a58259", "#457f92", "#a48d4b", "#587d58", "#af675a"]
rows = [parent, *children]
for index, (event, color) in enumerate(zip(rows, colors)):
    start = (event["start_us"] - parent["start_us"]) / 1000
    duration = (event["end_us"] - event["start_us"]) / 1000
    ax.barh(index, duration, left=start, height=0.55, color=color, edgecolor="none", zorder=3)
    ax.text(5.20, index, f"{duration:.3f}", va="center", ha="right", color="#45413b", fontsize=9)
ax.set_yticks(range(len(rows)), [e["key"] for e in rows])
ax.invert_yaxis()
ax.set_xlim(-0.03, 5.30)
ax.set_xticks([0, 1, 2, 3, 4])
ax.set_xlabel("相对 update 起点 / 毫秒", fontproperties=font)
ax.xaxis.grid(True, color="#e8e3da", linewidth=0.7, zorder=0)
ax.tick_params(axis="both", length=0, colors="#504d47")
for spine in ax.spines.values():
    spine.set_visible(False)
ax.set_title("T4：一个父区间，五个直接子区间", fontproperties=font, fontsize=15, pad=20, loc="left")
fig.text(0.955, 0.83, "时长/ms", ha="right", fontproperties=font, fontsize=9, color="#504d47")
fig.text(0.03, 0.025, "来自独立补采的 CPU 诊断；含采集开销，不是普通更新速度。", fontproperties=font, fontsize=9, color="#504d47")
fig.subplots_adjust(left=0.17, right=0.97, top=0.82, bottom=0.17)
svg = ROOT / "docs/public/images/training-systems/profiler-t4-intervals.svg"
png = ROOT / "research/reading/training-systems-profiler-figure.png"
svg.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(svg, metadata={"Date": None, "Description": "Saved T4 CPU diagnostic events from the fixed Lab67 recovery report; no synthesized measurements."})
svg.write_text("\n".join(line.rstrip() for line in svg.read_text(encoding="utf-8").splitlines()) + "\n", encoding="utf-8")
fig.savefig(png)
plt.close(fig)
print(json.dumps({"source_sha256": actual, "svg_sha256": hashlib.sha256(svg.read_bytes()).hexdigest(), "rows": len(rows)}))
