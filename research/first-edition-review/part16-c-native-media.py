"""Publish the display copies and numeric comparisons derived from all twelve C02 slots."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def export(record,media):
    media.mkdir(parents=True,exist_ok=False)
    nearest=json.loads((record/"nearest.json").read_bytes())
    matches={(r["sampler"],r["slot"]):r for r in nearest["rows"]}
    routes=["ddpm1000","ddim100","ddim50"]
    output={r:[] for r in routes}
    raw={}
    for route in routes:
        folder=record/"samples"/("C02-"+route)
        plan=json.loads((folder/"plan.json").read_bytes())
        last=plan["times"][-1]
        for i in range(4):
            directory=folder/f"slot-{i:02d}"
            report=json.loads((directory/"report.json").read_bytes())
            frames={}
            with np.load(directory/"states.npz",allow_pickle=False) as source:
                raw[route,i]=source["final"]
                times=[999,799,599,399,199,last]
                for name in ["final"]+[f"{kind}_{t}" for t in times for kind in ("state","clean")]:
                    x=source[name][0]
                    pixels=np.rint(np.clip(x/2+.5,0,1).transpose(1,2,0)*255).astype(np.uint8)
                    filename=f"{route}-{i}-{name}.png"
                    Image.fromarray(pixels).save(media/filename)
                    sha=hashlib.sha256(pixels.tobytes()).hexdigest()
                    if name=="final":assert sha==report["pixel_sha256"]
                    frames[name]=dict(file=filename,pixel_sha256=sha)
            hit=matches[route,i]
            output[route].append(dict(slot=i,seed=report["seed"],times=times,frames=frames,
                    initial_sha256=report["initial_sha256"],outside=report["outside_display"],pixel=hit["pixel"],pooled=hit["pooled"]))
    comparison=[]
    for i in range(4):
        assert len({output[r][i]["initial_sha256"] for r in routes})==1
        pairs={}
        for a,b in [(routes[0],routes[1]),(routes[0],routes[2]),(routes[1],routes[2])]:
            x,y=(np.clip(raw[r,i].astype(np.float64)/2+.5,0,1) for r in (a,b))
            pairs[a+"_"+b]=float(np.abs(x-y).mean())
        comparison.append(pairs)
    return dict(routes=output,display_float_mean_absolute_difference=comparison,reference_rows=nearest["reference_rows"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",type=Path,default=HERE/"part16-c-native")
    p.add_argument("--media",type=Path,default=ROOT/"docs/public/labs/cifar-chains")
    a=p.parse_args()
    lesson=export(a.record,a.media)
    (a.record/"lesson.json").write_bytes((json.dumps(lesson,indent=2)+"\n").encode())
