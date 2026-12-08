"""Export the 96 measured cells and draw their EMA errors relative to their zero baselines."""
import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt
from matplotlib.ticker import FuncFormatter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REC = HERE / "part16-conditional-diffusion/evaluation"
ROUTES = {"PIX": ("原图像素", "#155e75", "o"), "AE": ("普通 AE", "#b45309", "s"),
          "KL": ("KL", "#5144a2", "^"), "VQ": ("VQ", "#12745f", "D")}
SPLITS = {"train": "训练集", "dev": "开发集", "combination_holdout": "组合留出集"}


def export(font):
    font_manager.fontManager.addfont(font)
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    out = ROOT / "docs/public/labs/denoising-diagnostics"
    out.mkdir(parents=True, exist_ok=True)
    lesson = {}
    for split, label in SPLITS.items():
        lesson[split] = {}
        fig, ax = plt.subplots(figsize=(7.4, 4.0), layout="constrained")
        for route, (display, color, marker) in ROUTES.items():
            folder = REC / f"DE-{route}-101"
            report = json.loads((folder / "report.json").read_bytes())
            checked = json.loads((folder / "recheck.json").read_bytes())
            assert checked["job"] == report["job"] and checked["verified_prediction_images"] == 12288
            group = report["results"][split]
            times = list(map(int, group["by_time"]))
            rows = [{key: value["mse"] for key, value in cell["scores"].items()} for cell in group["by_time"].values()]
            lesson[split][route] = dict(n=len(group["ids"]), times=times, rows=rows,
                                       means=group["mean_over_eight_times"], report_sha256=hashlib.sha256((folder/"report.json").read_bytes()).hexdigest())
            ratios = [row["ema_given"] / row["zero"] for row in rows]
            ax.plot(times, ratios, color=color, marker=marker, label=display, lw=1.8, ms=4.5)
        ax.axhline(1, color="#545965", linestyle="--", linewidth=.9)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(times, labels=[str(t) for t in times])
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax.set_xlabel("加噪时间 t")
        ax.set_ylabel("有条件 EMA 误差 / 零预测误差")
        ax.set_title(label + " · 八个固定噪声水平")
        ax.grid(True, which="major", axis="y", color="#dce1e4", linewidth=.65)
        ax.spines[["right", "top"]].set_visible(False)
        ax.legend(loc="lower left", frameon=False, ncols=2)
        fig.savefig(out / (split + ".png"), dpi=145, metadata={"Software": "Matplotlib"})
        plt.close(fig)
    target = ROOT / "docs/.vitepress/theme/data/denoising-diagnostics.json"
    target.write_bytes((json.dumps(lesson, separators=(",", ":"), allow_nan=False) + "\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, required=True)
    export(parser.parse_args().font)
