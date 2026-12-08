"""Build fixed gallery strips and display counts directly from the scored FP32 images."""
import hashlib
import json
from pathlib import Path
import statistics

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REC=HERE/"part16-conditional-diffusion"
MATERIAL=ROOT/"labs/109-latent-image-generation/results/materials-first-v1"
PUBLIC=ROOT/"docs/public/labs/conditional-ddim"
ROUTES=("PIX","AE","KL","VQ")


def selection(route):
    return {"untrained":f"Z-{route}","long":f"S-{route}-101-n64-s1-r11",
            "short":f"S-{route}-101-n16-s1-r11","guided":f"S-{route}-101-n16-s3-r11",
            "short22":f"S-{route}-101-n16-s1-r22","guided22":f"S-{route}-101-n16-s3-r22"}


def read(p):
    return json.loads(p.read_bytes())


def strip(images, dest):
    assert images.shape==(4,32,32,3) and images.dtype==np.uint8
    horizontal=images.transpose(1,0,2,3).reshape(32,128,3)
    Image.fromarray(horizontal).save(dest)
    with Image.open(dest) as im:
        assert np.array_equal(np.asarray(im),horizontal)
    return hashlib.sha256(horizontal.tobytes()).hexdigest()


def export():
    PUBLIC.mkdir(parents=True,exist_ok=True)
    pix=np.load(MATERIAL/"evaluation-library.npy")
    refs=[json.loads(b) for b in (MATERIAL/"evaluation-library.jsonl").read_bytes().splitlines()]
    firsts=REC/"sample-galleries"
    firsts.mkdir(exist_ok=True)
    lesson={"conditions":[],"routes":{},"radius":read(MATERIAL/"scorer-contract.json")["acceptance_radius"]}
    for i in range(24):
        row=refs[i*16]
        cid=row["condition_id"]
        sha=strip(pix[i*16:i*16+4],PUBLIC/(cid+"-target.png"))
        original=row["condition"]
        labels={"red":"红色","green":"绿色","blue":"蓝色","square":"方形","disk":"圆形","upper_left":"左上",
                "upper_right":"右上","lower_left":"左下","lower_right":"右下"}
        label="、".join(labels[k] for k in original)
        lesson["conditions"].append(dict(id=cid,label=label,source="组合留出" if row["split"]=="combination_holdout" else "已见组合",
                                         target_sha256=sha))
    for route in ROUTES:
        lesson["routes"][route]={}
        for mode,name in selection(route).items():
            folder=REC/"samples"/name
            report=read(folder/"report.json")
            proof=read(REC/"sample-checks"/(name+".json"))
            assert proof["report_sha256"]==hashlib.sha256((folder/"report.json").read_bytes()).hexdigest()
            assert report["status"]=="complete" and proof["slots"]==report["completed"]==3072
            cells={}
            all_pixels=[]
            all_dist=[]
            for condition,stats in zip(lesson["conditions"],report["condition_results"],strict=True):
                cid=condition["id"]
                assert stats["condition"]==cid
                with np.load(folder/cid/"outputs.npz") as data:
                    samples=data["image"][:4]
                    all_pixels.append(samples)
                    # All displayed slots in this cohort have finite outputs in range.
                    assert np.isfinite(samples).all() and samples.min()>=-1 and samples.max()<=1
                    image=np.rint((samples.astype(np.float64)/2+.5)*255).astype(np.uint8).transpose(0,2,3,1)
                sha=strip(image,PUBLIC/(name+"-"+cid+".png"))
                rows=[json.loads(b) for b in (folder/cid/"slots.jsonl").read_bytes().splitlines()]
                dist=[r["distance"] for r in rows if r["distance"] is not None]
                all_dist.extend(dist)
                nearest=sum(bool(r["nearest"]) and not r["tied"] and r["nearest"].split("/")[1]==cid for r in rows)
                cells[cid]=dict(accepted=stats["accepted"],matched=stats["matched"],coverage=stats["coverage"],
                                support=len(stats["support"]),tv=stats["tv"],nearest_match=nearest,strip_sha256=sha)
            np.savez_compressed(firsts/(name+".npz"),first_four=np.stack(all_pixels))
            lesson["routes"][route][mode]=dict(job=name,planned=report["planned"],accepted=report["accepted"],matched=report["matched"],
                    passed_conditions=proof["passed_conditions"],cells=cells,nearest_match=sum(v["nearest_match"] for v in cells.values()),
                    median_distance=statistics.median(all_dist) if all_dist else None)
    (PUBLIC/"lesson.json").write_bytes((json.dumps(lesson,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n").encode())
    print(len(lesson["conditions"]),sum(len(v) for v in lesson["routes"].values()))


if __name__=="__main__":
    export()
