"""Show all first512 frozen points; the first plot clipped one G target point."""
from pathlib import Path
import math
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from b_materials import identity, save_json

HERE = Path(__file__).resolve().parent


def main():
    out = HERE / "results/visual-v2"
    figure = out / "populations-all-points.png"
    report = out / "population-report.json"
    if figure.exists() or report.exists():
        raise FileExistsError("Preserve first visual evidence.")
    panels, inputs = [], []
    for dataset in ("G", "M8"):
        arrays = []
        for field in ("noise", "target"):
            path = HERE / "results/materials-first-v1" / dataset / f"sample-dev-{field}.npy"
            arrays.append(np.load(path, allow_pickle=False)[:512])
            inputs.append(identity(path))
        n, y = arrays
        panels.append([n, .5*n+.5*y, y])
    max_abs = max(float(np.abs(p).max()) for row in panels for p in row)
    limit = math.ceil(max_abs*2)/2+.25
    fig, axes = plt.subplots(2, 3, figsize=(13, 8.5), constrained_layout=True)
    for row, dataset in enumerate(("G", "M8")):
        for col, label in enumerate(("Source", "Linear path at t=0.5", "Target")):
            p, ax = panels[row][col], axes[row, col]
            ax.scatter(p[:, 0], p[:, 1], s=8, alpha=.55, color=("#176b87", "#b77718", "#6534a1")[col])
            ax.set(xlim=(-limit, limit), ylim=(-limit, limit), title=dataset+" | "+label,
                   aspect="equal", xlabel="coordinate 1", ylabel="coordinate 2")
            ax.grid(alpha=.15)
    fig.suptitle("Original input populations | same first 512 frozen records\nCommon axes include every displayed point; no learned model", fontsize=13)
    fig.savefig(figure, dpi=150)
    plt.close(fig)
    save_json(report, {"scope": "fixed input visualization only", "source": identity(__file__), "inputs": inputs,
              "figure": identity(figure), "records_per_panel": 512, "max_absolute_coordinate": max_abs,
              "shared_axes": [-limit, limit], "points_outside_axes": 0, "original_G_target_points_outside_old_axes": 1,
              "old_plot_and_report_preserved": True, "model_results": None, "visual_review": "pending"})
    print(json.dumps({"figure": str(figure), "max_abs": max_abs, "axes": [-limit, limit]}))


if __name__ == "__main__":
    main()
