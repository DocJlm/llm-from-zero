"""Export the measured training curves, B1 coordinates and the first 64 real B2 predictions per job."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def curves(record,out,tasks):
    available={f.name for f in font_manager.fontManager.ttflist}
    family=next((name for name in ("Microsoft YaHei","Noto Sans CJK SC") if name in available),None)
    if family:plt.rcParams["font.family"]=family
    colors=("#236d83","#b54822","#6650a1")
    for task in tasks:
        fig,ax=plt.subplots(figsize=(6,3.2))
        fig.subplots_adjust(left=.13,right=.97,top=.95,bottom=.21)
        for seed,color in zip((101,202,303),colors,strict=True):
            path=record/"train"/f"B01-{task}-{seed}"/"trace.jsonl"
            losses=np.asarray([json.loads(r)["loss"] for r in path.read_bytes().splitlines()])
            means=losses.reshape(-1,100).mean(axis=1)
            ax.plot(np.arange(1,len(means)+1)*100,means,label=str(seed),color=color,lw=1.6)
        ax.set_xlabel("完成的参数更新数" if family else "Optimizer updates")
        ax.set_ylabel("训练噪声 MSE" if family else "Training noise MSE")
        ax.legend(title="训练种子" if family else "Training seed",frameon=False,ncol=3)
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.2)
        fig.savefig(out/(task+"-training.png"),dpi=145,facecolor="white")
        plt.close(fig)


def export(record,out,tasks):
    out.mkdir(parents=True,exist_ok=False)
    curves(record,out,tasks)
    lesson=read(record/"lesson.json")
    inventory=[]
    for row in lesson["samples"]:
        if row["task"] not in tasks:continue
        job=row["id"]
        src=record/"outcomes"/job
        with np.load(src/"samples.npz",allow_pickle=False) as data:
            all_points=row["task"]=="B1"
            points=data["x0"] if all_points else data["x0"][:64]
            raw=np.asarray(points,dtype="<f4",order="C").tobytes()
            (out/(job+".f32")).write_bytes(raw)
            entry=dict(id=job,sha256=sha(raw),slots=len(points),bytes=len(raw))
            if all_points:
                entry["outside_display"]=int((~np.isfinite(points).all(1)|(np.abs(points)>1.65).any(1)).sum())
            else:
                keys=("assignment","best_template","amplitude","rmse","margin","nearest_train_row","nearest_train_rmse")
                first64=[{k:(None if not np.isfinite(data[k][i]) else data[k][i].item()) for k in keys} for i in range(64)]
                details=(json.dumps(first64,indent=2,allow_nan=False)+"\n").encode()
                (out/(job+".json")).write_bytes(details)
                entry["details_sha256"]=sha(details)
                shutil.copyfile(src/"first-64.png",out/(job+".png"))
        inventory.append(entry)
    (out/"media.json").write_bytes((json.dumps(inventory,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode())
    print(len(inventory))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",type=Path,default=HERE/"part16-denoising-record")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--task",choices=("B1","B2"))
    a=p.parse_args()
    export(a.record,a.out,(a.task,) if a.task else ("B1","B2"))
