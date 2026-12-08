"""Write tiled PNGs, per-image scores and split-level counts from the registered AR results."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MATERIAL = ROOT/"labs/109-latent-image-generation/results/materials-first-v1"


def read(path):
    return json.loads(path.read_bytes())


def atlas(folder, name, rgb):
    n=len(rgb)
    cols=12
    sheet=Image.new("RGB",(32*cols,32*((n+cols-1)//cols)))
    for i,row in enumerate(rgb):
        sheet.paste(Image.fromarray(row),(32*(i%cols),32*(i//cols)))
    file=name+".png"
    sheet.save(folder/file)
    return dict(file=file,cols=cols,slot_sha256=[hashlib.sha256(row.tobytes()).hexdigest() for row in rgb])


def export(record,folder,seed):
    folder.mkdir(parents=True,exist_ok=False)
    lesson={}
    for split in ("train","dev","combination_holdout"):
        orig=np.load(MATERIAL/(split+".npy"),allow_pickle=False)
        rows=[json.loads(line) for line in (MATERIAL/(split+".jsonl")).read_bytes().splitlines()]
        group=dict(rows=[r["id"] for r in rows],images={},summary={})
        group["images"]["input"]=atlas(folder,split+"-input",orig)
        for route in ("AE","KL","VQ"):
            path=record/"evaluation"/f"AR-{route}-{seed}"
            summary=read(path/"report.json")["result"][split]
            for variant,scores in summary.items():
                key=route+"-"+variant
                data=read(path/(split+"-"+variant+".json"))
                assert [r["id"] for r in data]==group["rows"]
                with np.load(path/(split+"-"+variant+".npz"),allow_pickle=False) as f:
                    x=f["reconstruction"]
                    rgb=np.rint(np.clip(x/2+.5,0,1).transpose(0,2,3,1)*255).astype(np.uint8)
                entry=atlas(folder,split+"-"+key,rgb)
                entry["scores"]=[dict(full=r["mse"]["all"] if r["mse"] else None,
                                     stripe=r["mse"]["detail"] if r["mse"] else None,accepted=r["accepted"]) for r in data]
                group["images"][key]=entry
                group["summary"][key]=dict(rows=scores["rows"],accepted=scores["counts"]["accepted"],
                                          detail=scores["counts"]["detail"],mse=scores["mse"])
        lesson[split]=group
    (folder/"lesson.json").write_bytes((json.dumps(lesson,separators=(",",":"),allow_nan=False)+"\n").encode())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",type=Path,default=HERE/"part16-first-stage")
    p.add_argument("--out",type=Path,default=ROOT/"docs/public/labs/first-reconstruction")
    p.add_argument("--seed",type=int,default=101)
    a=p.parse_args()
    export(a.record,a.out,a.seed)
