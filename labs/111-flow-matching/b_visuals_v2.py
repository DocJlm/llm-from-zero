"""Shared-scale analytic figure, preserving first material plots and report."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from b_materials import oracle, identity, save_json

HERE = Path(__file__).resolve().parent


def main():
    out = HERE / "results/visual-v2"
    if out.exists():
        raise FileExistsError("Preserve visual evidence; use a new explicit version.")
    spec = json.loads((HERE / "b-inputs-v1.json").read_text(encoding="utf-8"))
    dist = next(d for d in spec["distributions"] if d["id"] == "M8")
    axis = np.linspace(-3, 3, 19)
    xx, yy = np.meshgrid(axis, axis)
    points = np.column_stack([xx.ravel(), yy.ravel()])
    levels = np.linspace(-16, 1, 35)
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6), constrained_layout=True)
    stats = []
    for ax, t in zip(axes, (.1, .5, .9)):
        val = oracle(dist, points, t)
        density = val["log_density"]
        contour = ax.contourf(xx, yy, density.reshape(xx.shape), levels=levels, cmap="Blues", extend="both")
        q = ax.quiver(points[:, 0], points[:, 1], val["velocity"][:, 0], val["velocity"][:, 1],
                      color="#a63418", angles="xy", scale_units="xy", scale=10)
        ax.quiverkey(q, .75, .075, 2., "2 units/time", labelpos="S", coordinates="axes", color="#a63418",
                     fontproperties={"size": 8})
        ax.set(xlim=(-3, 3), ylim=(-3, 3), title=f"t = {t}", aspect="equal", xlabel="coordinate 1", ylabel="coordinate 2")
        stats.append({"time": t, "min_log_density": float(density.min()), "max_log_density": float(density.max()),
                      "below_color_scale": int((density < levels[0]).sum()), "above_color_scale": int((density > levels[-1]).sum())})
    fig.colorbar(contour, ax=axes, shrink=.85, label="log p_t(x) | shared scale", ticks=[-16, -12, -8, -4, 0, 1])
    fig.suptitle("M8 analytic marginal velocity | linear independent path\nShared color and arrow scales; no learned model", fontsize=13)
    out.mkdir(parents=True)
    fig.savefig(out / "oracle-fields-shared-scale.png", dpi=150)
    plt.close(fig)
    clipping = []
    for d in spec["distributions"]:
        folder = HERE / "results/materials-first-v1" / d["id"]
        noise = np.load(folder / "sample-dev-noise.npy", allow_pickle=False)[:512]
        target = np.load(folder / "sample-dev-target.npy", allow_pickle=False)[:512]
        for label, array in (("source", noise), ("linear_midpoint", .5*(noise+target)), ("target", target)):
            clipping.append({"dataset": d["id"], "panel": label, "outside_original_axes": int(np.any(np.abs(array)>4, axis=1).sum())})
    save_json(out / "report.json", {"status": "analytic_plot_only", "source": identity(__file__),
              "inputs": [identity(HERE / "b_materials.py"), identity(HERE / "b-inputs-v1.json"), identity(HERE / "results/materials-first-v1/report.json")],
              "figure": identity(out / "oracle-fields-shared-scale.png"), "levels": levels.tolist(), "quiver_scale": 10,
              "grid": [19, 19], "domain": [-3, 3], "panels": stats, "original_population_axes_check": clipping,
              "first_plot_preserved": True, "model_results": None, "visual_review": "pending"})
    print(json.dumps({"figure": str(out / "oracle-fields-shared-scale.png"), "original_population_axes_check": clipping}))


if __name__ == "__main__":
    main()
