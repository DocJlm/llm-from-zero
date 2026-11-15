"""Rebuild the 1611 lesson table from the delivered source, tensors and generated answers."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REC = HERE/"part16-video-record"
LAB = ROOT/"labs/107-video-time-evidence"
MEDIA = ROOT/"docs/public/labs/video-selection"


def read(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def build():
    trace = read(REC/"inputs.json")
    run = read(REC/"answers/run.json")
    preview = read(MEDIA/"media.json")
    plan = read(LAB/"d-plan-v1.json")
    expected_jobs = [job for job in plan["jobs"] if job["group"]=="D02"]
    assert run["input_arrays_sha256"] == sha((REC/"inputs.npz").read_bytes())
    assert run["input_record_sha256"] == sha((REC/"inputs.json").read_bytes())
    assert run["device"] == "CPU" and run["threads"] == 1 and run["dtype"] == "float32"
    assert run["loading"]["checkpoint_sha256"] == plan["models"]["qwen3vl_2b"]["weight"]["upstream_lfs_sha256"]
    src = LAB/"results/media-first-v1/B01.mkv"
    assert sha(src.read_bytes()) == trace["source_sha256"] == preview["source"]
    raw = subprocess.check_output(["ffmpeg","-v","error","-nostdin","-i",str(src),"-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
    assert sha(raw)==trace["decoded_rgb_sha256"]
    frames = np.frombuffer(raw,dtype=np.uint8).reshape(13,64,96,3)
    originals = {}
    for key, r in preview["images"].items():
        file = MEDIA/r["file"]
        assert sha(file.read_bytes())==r["png_sha256"]
        with Image.open(file) as image:
            originals[key]=image.convert("RGB").tobytes()
        assert sha(originals[key])==r["pixel_sha256"]
    timeline = []
    for row, frame in zip(trace["frames"],frames,strict=True):
        assert originals[row["content_id"]]==frame.tobytes()
        timeline.append(dict(content_id=row["content_id"],ms=int(row["pts_tick"])))
    assert preview["preview"]["pts_ms"]==[f["ms"] for f in timeline]
    assert sha((MEDIA/preview["preview"]["file"]).read_bytes())==preview["preview"]["sha256"]
    labels={"all13":"全部 13 帧","uniform_midpoint8":"均匀取 8 帧","uniform_midpoint4":"均匀取 4 帧"}
    views=[]
    with np.load(REC/"inputs.npz",allow_pickle=False) as data:
        for v, job in zip(trace["selections"],expected_jobs,strict=True):
            name=v["sampling"]
            if name=="all13":
                expected=list(range(13))
            else:
                k={"uniform_midpoint4":4,"uniform_midpoint8":8}[name]
                expected=[min(range(13),key=lambda n:abs(2*k*n-(2*i+1)*13)) for i in range(k)]
            assert expected==v["indices"] and v["job"]==job["id"]
            seq=expected+([expected[-1]] if len(expected)%2 else [])
            assert v["patched_indices"]==v["returned_metadata_indices"]==seq
            assert v["time_strings"]==[f"<{(a/25 + b/25)/2:.1f} seconds>" for a,b in zip(seq[::2],seq[1::2])]
            t,h,w=v["visual_grid"]
            patches=data[name+"_patches"]
            inverse=patches.reshape(t,h//2,w//2,2,2,3,2,16,16).transpose(0,6,5,1,3,7,2,4,8).reshape(2*t,3,h*16,w*16)
            restored=np.rint((inverse+1)*127.5).clip(0,255).astype(np.uint8)
            assert np.array_equal(restored,frames[seq].transpose(0,3,1,2))
            assert sha(restored.tobytes())==v["recovered_rgb_sha256"]
            ids=data[name+"_input_ids"][0]
            assert len(ids)==v["input_length"] and (ids==151656).sum()==v["visual_positions"]
            assert data[name+"_attention_mask"].all()
            answer=read(REC/"answers"/(job["id"]+".json"))
            assert answer["condition"]==job and answer["input_ids"]==ids.tolist() and answer["indices"]==expected
            lamp=[i for i in expected if timeline[i]["content_id"].endswith("-light")]
            card=[i for i in expected if timeline[i]["content_id"].startswith("slot-")]
            ref="C" if not lamp or not card or lamp[0]==card[0] else "A" if lamp[0]<card[0] else "B"
            parsed=answer["raw"].strip()
            choice=parsed if parsed in {"A","B","C"} else None
            assert (ref,choice,ref==choice)==(answer["view_reference"],answer["choice"],answer["matches"])
            assert answer["stop"]==("eos" if answer["tokens"][-1] in run["generation"]["eos_token_id"] else "token_limit")
            views.append(dict(id=job["id"],label=labels[name],indices=expected,time_strings=v["time_strings"],
                              input_length=len(ids),visual_positions=v["visual_positions"],reference=ref,raw=answer["raw"]))
    return dict(frames=timeline,views=views)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    lesson=build()
    if args.write:
        (REC/"lesson.json").write_bytes((json.dumps(lesson,ensure_ascii=False,indent=2)+"\n").encode())
    else:
        assert lesson==read(REC/"lesson.json")
    print([(v["id"],v["reference"],v["raw"]) for v in lesson["views"]])
