"""Independent scoring from archived raw NPY bytes. No neural network, no sampling."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import argparse
import io
import json
import math
from pathlib import Path
import statistics
import sys
from zipfile import ZipFile

import numpy as np

HERE=Path(__file__).resolve().parent
BASE=HERE/"part16-lab112"
LAB=HERE.parents[1]/"labs/112-video-generation"
sys.path.insert(0,str(LAB))
from b_read_splits import frame,COLORS,INDEX

SEEDS=(101,103,107,109)
RUNS=[f"{a}-{s}" for a in ("independent","coupled") for s in (11,29,47)]
MODES=("joint","frame-only","motion-only","shuffled")
TOL=1e-10


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def lines(p):
    return [json.loads(line) for line in p.read_bytes().splitlines()]


def contains(values, expected):
    for k,v in expected.items():
        if type(v)==float:
            assert math.isclose(values[k],v,abs_tol=TOL,rel_tol=1e-12),(k,values[k],v)
        else:
            assert values[k]==v,(k,values[k],v)


def target(row):
    x,y=row["positions"][0]
    v=row["direction"]*row["speed_pixels_per_frame"]
    return np.frombuffer(b"".join(frame(x+v*t,y,row["color"]) for t in range(9)),dtype=np.uint8).reshape(9,64,64,3)


def score(raw,row,truth):
    x=np.load(io.BytesIO(raw),allow_pickle=False)
    assert x.shape==(9,64,64,3) and x.dtype==np.uint8
    assert np.array_equal(x[0],truth[0])
    pixels=x[1:].astype(np.int16)
    palette=np.array(list(COLORS[row["color"]]),dtype=np.int16)
    mask=np.ones(pixels.shape[:-1],dtype=bool)
    for k,c in enumerate(palette):
        mask &= (pixels[:,:,:,k]>=c-24)&(pixels[:,:,:,k]<=c+24)
    details=[]
    xy=[row["positions"][0]]
    diffs=[]
    for t,m in enumerate(mask,1):
        cols=np.flatnonzero(m.any(axis=0))
        rows=np.flatnonzero(m.any(axis=1))
        area=int(m.sum())
        box=[int(cols[0]),int(rows[0]),int(cols[-1]+1),int(rows[-1]+1)] if area else None
        good=30<=area<=90 and 6<=box[2]-box[0]<=10 and 6<=box[3]-box[1]<=10
        details.append(dict(valid=good,area=area,box=box,reason=None if good else "palette_area_or_box_outside_protocol"))
        if good:
            xy.append(box[:2])
            diffs.append(tuple(abs(a-b) for a,b in zip(xy[-1],row["positions"][t],strict=True)))
    n=len(diffs)
    vx=sum((j-4)*p[0] for j,p in enumerate(xy))/60 if n==8 else None
    dx=sum(t[0] for t in diffs)
    dy=sum(t[1] for t in diffs)
    squared=np.square(pixels-truth[1:],dtype=np.int64)
    mse=int(squared.sum())/(8*64*64*3)
    fg=sum(int(squared[t,y:y+8,x:x+8].sum()) for t,(x,y) in enumerate(row["positions"][1:]))
    return dict(valid_future_frames=n,future_frames=8,frame_details=details,horizontal_error_sum=dx,
                vertical_error_sum=dy,horizontal_mae=dx/n if n else None,complete_detection=n==8,
                task_success=n==8 and max(max(pair) for pair in diffs)<=2,
                direction_correct=n==8 and vx*row["direction"]>.25,velocity=vx,
                velocity_error=None if vx is None else abs(vx-row["direction"]*row["speed_pixels_per_frame"]),
                endpoint_error=diffs[-1][0] if details[-1]["valid"] else None,first_frame_exact=True,
                future_pixel_mse=mse,future_psnr=20*math.log10(255)-10*math.log10(mse) if mse else "Infinity",
                foreground_pixel_mse=fg/(8*64*3))


def summarize(rows):
    n=len(rows)
    metrics=[r["metrics"] for r in rows]
    success=sum(m["task_success"] for m in metrics)
    complete=sum(m["complete_detection"] for m in metrics)
    valid=sum(m["valid_future_frames"] for m in metrics)
    dx=sum(m["horizontal_error_sum"] for m in metrics)
    dy=sum(m["vertical_error_sum"] for m in metrics)
    direction=sum(m["direction_correct"] for m in metrics)
    return dict(requested=n,evaluated=n,failed=0,valid_future_frames=valid,requested_future_frames=n*8,
        valid_frame_coverage=valid/(8*n),successful=success,success_rate=success/n,complete=complete,
        complete_detection_rate=complete/n,direction_correct=direction,direction_success_rate=direction/n,
        horizontal_sum=dx,vertical_sum=dy,conditional_horizontal_mae=dx/valid if valid else None)


def describe(rows):
    s=summarize(rows)
    def mean(key):
        return statistics.mean(r["metrics"][key] for r in rows)
    return dict(**s,mean_future_mse=mean("future_pixel_mse"),mean_foreground_mse=mean("foreground_pixel_mse"),
                mean_unclipped_outside_fraction=statistics.mean(r["out_of_range_fraction"] for r in rows),
                mean_mse_including_copied_first=mean("future_pixel_mse")*8/9)


def group(rows,key):
    return {v:describe([r for r in rows if r[key]==v]) for v in sorted({r[key] for r in rows})}


def verify(name,step,split,mode,dataset,selection):
    val=split=="validation"
    assert (selection is None)==val
    slug=f"step-{step:06}" if val else split+"--"+mode
    root=BASE/("validation-v1" if val else "held-v1")/name/slug
    meta=read(root/"report.json")
    assert read(root/"COMMITTED.json")==dict(report=sha(root/"report.json"))
    assert meta["status"]=="completed" and meta["selection"]==selection
    assert meta["protocol"]["source"]==sha(LAB/"b_cpu_matrix.py")
    train=BASE/"training-v1"/name
    assert meta["training"]==read(train/"COMMITTED.json")
    assert meta["checkpoint"]==sha(train/f"step-{step:06}.pt")
    assert meta["archive"]==sha(root/"clips.zip") and meta["log"]==sha(root/"records.jsonl")
    requests=[r for r in dataset if r["split"]==split]
    assert len(requests)==(20 if split=="test_speed_ood" else 40)
    rows=lines(root/"records.jsonl")
    assert len(rows)==len(requests)*4==meta["expected"] and meta["actual_calls"]==32*len(rows)
    with ZipFile(root/"clips.zip") as archive:
        assert archive.namelist()==[f"{r['id']}__seed{s}.npy" for r in requests for s in SEEDS]
        for i,r in enumerate(requests):
            other=requests[(i+1)%len(requests)]
            truth=target(r)
            for j,seed in enumerate(SEEDS):
                item=rows[4*i+j]
                contains(item,dict(id=r["id"],run=name,step=step,split=split,mode=mode,condition=r["condition"],
                    group_id=r["group_id"],family_id=r["family_id"],seed=seed,calls=32,steps=32,status="ok",
                    condition_mode=mode,file=f"{r['id']}__seed{seed}.npy",
                    rotated_from=other["id"] if mode=="shuffled" else None,
                    visible_motion=None if mode=="frame-only" else other["condition"] if mode=="shuffled" else r["condition"]))
                assert 0<=item["out_of_range_fraction"]<=1
                raw=archive.read(item["file"])
                assert sha256(raw).hexdigest()==item["sha256"]
                metrics=score(raw,r,truth)
                assert set(item["metrics"])==set(metrics)
                contains(item["metrics"],metrics)
    assert summarize(rows)==meta["summary"]
    result=dict(report=sha(root/"report.json"),archive=meta["archive"],step=step,summary=describe(rows),
                sample_seeds=group(rows,"seed"),families=group(rows,"family_id"),groups=group(rows,"group_id"))
    if not val:
        result["conditions"]=group(rows,"id")
    return result


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=("validation","held"))
    parser.add_argument("--run",required=True,choices=RUNS)
    args=parser.parse_args()
    name=args.run
    index=LAB/"results/b-data-family-v2/clips.jsonl"
    assert sha(index)==INDEX["v2"]
    dataset=lines(index)
    dest=BASE/"audit-v1"/args.stage
    dest.mkdir(parents=True,exist_ok=True)
    result=dict(run=name,stage=args.stage,source=sha(Path(__file__)),results={})
    if args.stage=="validation":
        scores=[]
        for step in range(200,2001,200):
            record=verify(name,step,"validation","joint",dataset,None)
            result["results"][step]=record
            s=record["summary"]
            n=s["valid_future_frames"]
            scores.append((-s["successful"],int(n==0),Fraction(s["horizontal_sum"],n) if n else Fraction(0),step))
            print(name,step,flush=True)
        result["best"]=sorted(scores)[0][-1]
    else:
        selection=BASE/"selection-v1/selection.json"
        assert read(selection.with_name("COMMITTED.json"))==dict(selection=sha(selection))
        winner=read(selection)["choices"][name]
        step=winner["step"]
        prior=read(BASE/"audit-v1/validation"/(name+".json"))
        assert prior["best"]==step and winner["validation"]==prior["results"][str(step)]["report"]
        for split in ("test","test_speed_ood"):
            for mode in MODES:
                result["results"][split+"--"+mode]=verify(name,step,split,mode,dataset,sha(selection))
                print(name,split,mode,flush=True)
    with (dest/(name+".json")).open("xb") as f:
        f.write((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())


if __name__=="__main__":
    main()
