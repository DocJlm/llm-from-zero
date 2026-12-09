"""Standard-library reader for the published, fixed first test group. No pickle, no trained inference."""
from hashlib import sha256
import json
from pathlib import Path
import argparse

from b_read_splits import COLORS,INDEX,frame

LAB=Path(__file__).resolve().parent
PUBLIC=LAB.parents[1]/"docs/public/labs/video-motion"
GROUP="x24_y40_teal"


def sha(raw):
    return sha256(raw).hexdigest()


def inspect_frame(pixels, color):
    r,g,b=COLORS[color]
    points=[i//3 for i in range(0,len(pixels),3) if abs(pixels[i]-r)<=24 and
            abs(pixels[i+1]-g)<=24 and abs(pixels[i+2]-b)<=24]
    box=None
    if points:
        x=[p%64 for p in points]
        box=[min(x),points[0]//64,max(x)+1,points[-1]//64+1]
    valid=bool(30<=len(points)<=90 and 6<=box[2]-box[0]<=10 and 6<=box[3]-box[1]<=10)
    return dict(area=len(points),box=box,valid=valid)


def inputs():
    raw=(LAB/"results/b-data-family-v2/clips.jsonl").read_bytes()
    if sha(raw)!=INDEX["v2"]:
        raise ValueError("Wrong material index")
    rows=[json.loads(line) for line in raw.splitlines()]
    assert next(r for r in rows if r["split"]=="test")["group_id"]==GROUP
    return {r["id"]:r for r in rows if r["group_id"]==GROUP}


def check(root=PUBLIC):
    index=json.loads((root/"index.json").read_bytes())
    rows=inputs()
    expected={f"{arch}-{training}-{seed}-{r['id']}" for arch in ("independent","coupled")
              for training in (11,29,47) for seed in (101,103,107,109) for r in rows.values()}
    assert len(expected)==144 and set(index["clips"])==expected
    assert index["group"]==GROUP and len(index["targets"])==6
    results={}
    for name,r in rows.items():
        target=b"".join(frame(x,y,r["color"]) for x,y in r["positions"])
        assert sha(target)==r["clip_rgb_sha256"]==index["targets"][name]
        assert target==(root/(name+".rgb")).read_bytes()
    for key in sorted(expected):
        record=index["clips"][key]
        arch,training,seed,name=key.split("-",3)
        r=rows[name]
        assert record["step"]==index["choices"][arch+"-"+training]
        raw=(root/(key+".rgb")).read_bytes()
        if len(raw)!=9*12288 or sha(raw)!=record["sha256"]:
            raise ValueError("Changed RGB file: "+key)
        assert sha(raw[:12288])==r["first_frame_sha256"]
        details=[inspect_frame(raw[j*12288:(j+1)*12288],r["color"]) for j in range(1,9)]
        assert details==record["frames"]
        valid=[(f["box"],p) for f,p in zip(details,r["positions"][1:],strict=True) if f["valid"]]
        success=len(valid)==8 and all(max(abs(b[0]-p[0]),abs(b[1]-p[1]))<=2 for b,p in valid)
        assert success==record["success"]
        results[key]=dict(valid=len(valid),success=success,step=record["step"],frames=details,
                         horizontal_mae=sum(abs(b[0]-p[0]) for b,p in valid)/len(valid) if valid else None)
    return results


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable checks")
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--clip",default="independent-11-101-x24_y40_teal_left_s1")
    args=cli.parse_args()
    records=check()
    if args.clip not in records:
        cli.error("Unknown selection")
    print(json.dumps(dict(clip=args.clip,selected=records[args.clip],clips=len(records),future_frames=8*len(records),
                          valid_total=sum(r["valid"] for r in records.values()),
                          successful=sum(r["success"] for r in records.values()),new_calls=0),indent=2))
