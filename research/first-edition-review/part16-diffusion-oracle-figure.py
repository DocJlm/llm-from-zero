"""Plot all saved B04 output slots at the same scale; use the declared radius for color."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RECORD=HERE/"part16-diffusion-oracle"


def main(out):
    out.mkdir(parents=True,exist_ok=False)
    design=json.loads((ROOT/"labs/108-image-diffusion/b-design-v1.json").read_bytes())["B1"]
    chinese=next((font_manager.findfont(name,fallback_to_default=False) for name in ("Microsoft YaHei","Noto Sans CJK SC")
                  if name in {f.name for f in font_manager.fontManager.ttflist}),None)
    if chinese:plt.rcParams["font.family"]=font_manager.FontProperties(fname=chinese).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    names=("ddpm256","ddim64","ddim16")
    for seed in (11,22):
        fig,axes=plt.subplots(1,3,figsize=(10,4),sharex=True,sharey=True)
        fig.subplots_adjust(left=.065,right=.985,bottom=.16,top=.80,wspace=.16)
        for ax,key,label in zip(axes,names,("DDPM · 256","DDIM · 64","DDIM · 16"),strict=True):
            source=RECORD/f"B04-B1-{key}-{seed}"
            stats=json.loads((source/"report.json").read_bytes())["statistics"]
            with np.load(source/"samples.npz",allow_pickle=False) as rows:
                xy=rows["x0"]
                valid=rows["assignment"]!=8
            assert np.isfinite(xy).all() and np.abs(xy).max()<1.65
            for c in design["centers"]:
                ax.add_patch(Circle(c,design["radius"],facecolor="none",edgecolor="#a0a5a2",lw=.8))
            ax.scatter(*xy[valid].T,s=2,c="#20587a",alpha=.48,linewidths=0)
            ax.scatter(*xy[~valid].T,s=6,c="#be472c",alpha=.84,linewidths=0)
            n=stats["mode_counts_and_invalid"][-1]
            caption=f"圆外 {n} / {len(xy)}" if chinese else f"Outside: {n} / {len(xy)}"
            ax.set_title(label+"\n"+caption,fontsize=11)
            ax.set(xlim=(-1.65,1.65),ylim=(-1.65,1.65),xticks=[-1,0,1],yticks=[-1,0,1],aspect="equal",xlabel="x")
            ax.spines[["top","right"]].set_visible(False)
        axes[0].set_ylabel("y")
        fig.savefig(out/f"seed-{seed}.png",dpi=145,facecolor="white")
        plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    main(p.parse_args().out)
