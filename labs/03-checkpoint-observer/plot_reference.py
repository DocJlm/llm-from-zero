"""Make the lesson figure from the checked-in, genuine CPU observation record.

Optional plotting dependency: matplotlib. The experiment itself does not need it.
Use --font-file for a local Chinese font, or the plot falls back to English labels.
"""
import argparse
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--font-file", type=Path)
args = parser.parse_args()
font = FontProperties(fname=str(args.font_file)) if args.font_file else None
record = json.loads(Path(__file__).with_name("results").joinpath("reference-cpu.json").read_text(encoding="utf-8"))
assert record["complete"]
checkpoints = record["checkpoints"]
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "svg.hashsalt": "llm-from-zero-pythia-observer"})
for mobile in [False, True]:
    plt.rcParams["font.size"] = 13 if mobile else 11
    fig, axes = plt.subplots(2 if mobile else 1, 1 if mobile else 2,
                            figsize=(5.6, 7.2) if mobile else (9.5, 4.2),
                            sharey=True, layout="constrained")
    for ax, language, color in zip(axes, ["en", "zh"], ["#2563eb", "#be123c"]):
        values = [c["by_language"][language]["mean_nll"] for c in checkpoints]
        # Discrete snapshots: no invented observations between checkpoints.
        ax.bar([0, 1, 2], values, width=.58, color=color, alpha=.86)
        for x, value in enumerate(values):
            ax.text(x, value + .2, f"{value:.3f}", ha="center")
        ax.set_xticks([0, 1, 2], ["step 0", "step 3,000", "step 143,000"])
        ax.set_ylim(0, 12.2)
        ax.grid(axis="y", color="#e2e8f0")
        ax.set_axisbelow(True)
        targets = checkpoints[0]["by_language"][language]["scored_tokens"]
        label = (f"英文 3 句 · {targets} 个预测位置" if language == "en" else f"中文 3 句 · {targets} 个预测位置") if font else f"{language.upper()}: 3 sentences, {targets} targets"
        ax.set_title(label, fontproperties=font, pad=14)
        if mobile or language == "en":
            ax.set_ylabel("平均负对数概率（越低越好）" if font else "Mean NLL (lower is better)", fontproperties=font)
    fig.suptitle("同一句话，训练前后的预测怎样变化" if font else "Fixed texts at three Pythia-70M checkpoints", fontproperties=font, fontsize=16)
    suffix = "-mobile" if mobile else ""
    out = ROOT / f"docs/public/images/experiments/pythia-checkpoints{suffix}.svg"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, metadata={"Date": None, "Description": "Measured CPU FP32 eager results; six original teaching texts; each language is a separate comparison, not a benchmark."})
    plt.close(fig)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(out)
