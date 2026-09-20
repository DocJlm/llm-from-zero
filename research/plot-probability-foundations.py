"""Generate original mathematical figures; no observed/model training data.

Run with the bundled Python containing matplotlib and NumPy.
Font can be supplied via --font for reproducibility outside Windows.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/msyh.ttc"))
    args = parser.parse_args()
    if not args.font.is_file():
        parser.error("请用 --font 指向支持中文的字体文件")
    font_manager.fontManager.addfont(str(args.font))
    family = font_manager.FontProperties(fname=str(args.font)).get_name()
    plt.rcParams.update({"font.family": family, "font.size": 14,
                         "axes.unicode_minus": False, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.facecolor": "white"})
    root = Path(__file__).resolve().parents[1]
    output = root / "docs/public/images/math"
    output.mkdir(parents=True, exist_ok=True)
    blue, orange, ink = "#245C8F", "#A95519", "#233343"

    fig, (upper, lower) = plt.subplots(2, 1, figsize=(6.4, 8.1), layout="constrained")
    upper.bar([0, 1, 2], [.25, .5, .25], width=.45, color=blue)
    upper.set(xticks=[0, 1, 2], ylim=(0, .63), xlabel="错题数 X", ylabel="P(X=x)",
              title="离散分布：每个取值各占多少概率")
    for x, p in zip([0, 1, 2], [.25, .5, .25]):
        upper.text(x, p+.02, str(p), ha="center", color=ink)
    upper.set_yticks([0, .25, .5])
    lower.plot([-.035, 0, 0, .5, .5, .535], [0, 0, 2, 2, 0, 0], color=blue, lw=2.4)
    lower.fill_between([.1, .2], [2, 2], color=orange, alpha=.35, hatch="///", edgecolor=orange)
    lower.text(.26, 2.33, "整块面积 = 2 × 0.5 = 1", ha="center", color=ink)
    lower.annotate("阴影面积\n2 × 0.1 = 0.2", xy=(.15, 1), xytext=(.32, .9),
                   ha="center", va="center", color=orange,
                   arrowprops={"arrowstyle": "->", "color": orange, "lw": 1.4})
    lower.set(xlim=(-.035, .535), ylim=(0, 2.85), xticks=[0, .1, .2, .3, .4, .5],
              yticks=[0, 1, 2], xlabel="等待时间 t（秒）", ylabel="密度 f(t)（每秒）",
              title="连续均匀分布：区间下方的面积才是概率")
    fig.savefig(output / "probability-mass-and-density.png", dpi=180)
    plt.close(fig)

    p_correct = .75
    q_correct = np.linspace(.0001, .9999, 9999)
    ce = -p_correct*np.log2(q_correct) - (1-p_correct)*np.log2(1-q_correct)
    def score(q):
        return float(-p_correct*np.log2(q) - (1-p_correct)*np.log2(1-q))
    fig, ax = plt.subplots(figsize=(6.4, 5.5), layout="constrained")
    ax.plot(q_correct, ce, color=blue, lw=2.4)
    ax.set(xlim=(0, 1), ylim=(0, 3), xticks=[0, .25, .5, .75, 1],
           xlabel="预测答对概率 q（预测答错为 1−q）", ylabel="交叉熵（bit / 次）",
           title="实际答对概率固定为 0.75 时")
    ax.grid(axis="y", alpha=.16)
    for q, label, where in [(0.5, "q=0.5\n损失 1", (.23, .62)),
                             (.75, "q=0.75\n损失约 0.8113", (.69, .26)),
                             (.99, "q=0.99\n损失约 1.6718", (.73, 2.22))]:
        ax.scatter([q], [score(q)], color=orange, s=42, zorder=3)
        ax.annotate(label, xy=(q, score(q)), xytext=where, ha="center", va="center",
                    color=ink, arrowprops={"arrowstyle": "->", "color": orange})
    fig.savefig(output / "cross-entropy-overconfidence.png", dpi=180)
    plt.close(fig)
    report = {"kind": "mathematical_illustration_not_measurement", "font": family,
              "discrete": {"values": [0, 1, 2], "probabilities": [.25, .5, .25]},
              "uniform": {"support_seconds": [0, .5], "density_per_second": 2,
                          "shaded_interval_seconds": [.1, .2], "shaded_probability": .2},
              "cross_entropy": {"true_probabilities": [.75, .25], "base": 2,
                                "q_range_plotted": [.0001, .9999], "points": len(q_correct),
                                "y_axis_displayed": [0, 3],
                                "values": {str(q): score(q) for q in [.5, .75, .99]},
                                "at_q_zero_or_one": "positive infinity, outside finite plot"}}
    (root / "research/reading/probability-figure-values.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
