"""Display only the registered first four slots per condition. Score nothing from PNG."""
import argparse
from importlib import import_module
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

stats = import_module("part16-generation-statistics")


def contact(job, dest, starts, table):
    folder,proof,report = stats.job_inputs(job,starts)
    pixels = np.zeros((8*32,12*32,4),dtype=np.uint8)
    missing = []
    for i,cid in enumerate(table):
        rows,meta = stats.rows_for(folder,report,i,cid)
        source = folder / cid / "outputs.npz"
        assert stats.digest(source) == meta["files"]["outputs.npz"]
        with np.load(source,allow_pickle=False) as data:
            image = data["image"]
        assert image.shape == (128,3,32,32) and image.dtype == np.float32
        for j,row in enumerate(rows[:4]):
            tile = image[j].transpose(1,2,0).astype(np.float64)
            valid = bool(np.isfinite(tile).all() and np.max(np.abs(tile))<=1)
            assert valid == (row["completed"] and row["finite"] and row["bounded"])
            if not valid:
                missing.append(row["slot"])
                continue
            y = 32*(i%8)
            x = 32*(4*(i//8)+j)
            pixels[y:y+32,x:x+32,:3] = np.rint((tile*.5+.5)*255).astype(np.uint8)
            pixels[y:y+32,x:x+32,3] = 255
    name = job["id"]
    path = dest / (name+".png")
    buffer = io.BytesIO()
    Image.fromarray(pixels).save(buffer,format="PNG")
    if not path.exists():
        path.write_bytes(buffer.getvalue())
    with Image.open(path) as decoded:
        assert decoded.mode=="RGBA" and np.array_equal(np.asarray(decoded),pixels)
    return dict(job=name,report_sha256=proof["report_sha256"],png_sha256=stats.digest(path),
                transparent_slots=missing,displayed=96-len(missing))


def run(dest, checked_only):
    dest.mkdir(parents=True,exist_ok=True)
    plan = stats.read(stats.LAB / "b-plan-v1.json")
    pending,entries,starts = [],[],{}
    table = stats.supports()
    for job in plan["jobs"]:
        if job["group"] not in ("S","Z"):
            continue
        name = job["id"]
        if not (stats.REC / "sample-checks" / (name+".json")).exists():
            pending.append(name)
            continue
        entries.append(contact(job,dest,starts,table))
        print(name,flush=True)
    assert len(entries)+len(pending)==100 and (checked_only or not pending)
    rows = [[cid for k,cid in enumerate(table) if k%8==i] for i in range(8)]
    manifest = dict(layout="Each row has three groups of four 32x32 tiles in original slot order 0,1,2,3. "
                           "Invalid outputs stay transparent. Failed template matches remain visible.",
                    condition_groups=rows,slots_per_sheet=96,registered=len(entries),pending=pending,entries=entries)
    (dest / "index.json").write_bytes((json.dumps(manifest,indent=2)+"\n").encode())
    print(len(entries),"sheets",len(pending),"pending")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=stats.REC/"sample-contacts")
    parser.add_argument("--checked-only",action="store_true")
    args = parser.parse_args()
    run(args.out,args.checked_only)
