"""Plot nearest-template error counts from the three measured AE training splits."""
import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt
from matplotlib.ticker import MaxNLocator, StrMethodFormatter

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / "labs/109-latent-image-generation"
RECORD = HERE / "part16-first-stage"


def render(font, output):
    font_manager.fontManager.addfont(font)
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    contract = json.loads((LAB / "results/materials-first-v1/scorer-contract.json").read_bytes())
    radius = contract["acceptance_radius"]
    lines = []
    reference_ids = None
    for seed, color, style in ((101, "#046977", "-"), (202, "#b14f08", "--"), (303, "#634da2", "-.")):
        folder = RECORD / "evaluation" / f"AR-AE-{seed}"
        rows = json.loads((folder / "train-mode.json").read_bytes())
        ids = [r["id"] for r in rows]
        if reference_ids is None:
            reference_ids = ids
        assert len(set(ids)) == len(rows) == 216 and ids == reference_ids
        assert all(not r["tied"] and r["invalid_input"] is None and math.isfinite(r["rmse"]) for r in rows)
        errors = sorted(r["rmse"] for r in rows)
        accepted = bisect_right(errors, radius)
        report = json.loads((folder / "report.json").read_bytes())
        assert accepted == report["result"]["train"]["mode"]["counts"]["accepted"]
        assert all(r["accepted"] == (r["rmse"] <= radius) for r in rows)
        lines.append((seed, color, style, errors, accepted))
    limit = math.ceil((max(data[-1] for _, _, _, data, _ in lines) + .0008) / .005) * .005
    fig, ax = plt.subplots(figsize=(9, 5.1))
    fig.subplots_adjust(top=.77, left=.105, right=.973, bottom=.16)
    fig.suptitle("同一批 216 张训练图，三次独立训练的普通 AE", x=.065, ha="left",
                 color="#192f40", fontsize=16, weight="bold", y=.964)
    ax.axvspan(0, radius, color="#ecf4ef")
    ax.axvline(radius, color="#4e6056", linewidth=1.25, linestyle=":")
    for seed, color, style, errors, accepted in lines:
        ax.step([0, *errors, limit], [*range(217), 216], where="post",
                color=color, linewidth=2, linestyle=style, label=f"种子 {seed}   通过 {accepted} 张")
    ax.text(radius, 230, f"接受半径 {radius:.5f}", ha="center", color="#374f41", fontsize=10.5)
    ax.set_xlim(0, limit)
    ax.set_ylim(-5, 225)
    ax.set_yticks([0, 54, 108, 162, 216])
    ax.xaxis.set_major_locator(MaxNLocator(nbins=7, steps=[1,2,5,10]))
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:.3f}"))
    ax.set_xlabel("重建图到最近模板的均方根误差", labelpad=7, fontsize=11)
    ax.set_ylabel("误差不超过横轴取值的图像数", labelpad=8, fontsize=11)
    ax.set_axisbelow(True)
    ax.grid(axis="y", linewidth=.6, color="#d4dfdf")
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_color("#859297")
    ax.tick_params(colors="#334554")
    fig.legend(loc="upper left", bbox_to_anchor=(.055,.908), ncols=3, frameon=False, fontsize=11)
    output.parent.mkdir(exist_ok=True, parents=True)
    fig.savefig(output, dpi=150, metadata={"Software":"Matplotlib"})
    plt.close(fig)
    for seed, _, _, errors, accepted in lines:
        print(seed, errors[0], errors[-1], accepted)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    render(args.font, args.out)
