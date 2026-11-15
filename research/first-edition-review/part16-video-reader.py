"""Replay the browser download and compare its decoded frames, processor tensors and full model answers."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
from zipfile import ZipFile

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main(archive, python, weights, scratch):
    spec=read(HERE/"part16-video-bundle.json")
    assert sha(archive.read_bytes())==spec["sha256"]
    temp=Path(tempfile.mkdtemp(prefix="llm0-video-reader-"))
    with ZipFile(archive) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(spec["members"])
        for k,h in spec["members"].items():
            assert sha(z.read("video-time-evidence/"+k))==h
        z.extractall(temp)
    base=temp/"video-time-evidence"
    review=Path("research/first-edition-review")
    record=base/review/"part16-video-record"
    lab=Path("labs/107-video-time-evidence")
    runs=[]
    def run(script,*params):
        began=time.perf_counter()
        log=temp/("command-%02d.log"%len(runs))
        with log.open("wb") as stream:
            proc=subprocess.run([str(python),"-B","-X","utf8",str(script),*map(str,params)],cwd=base,stdout=stream,stderr=subprocess.STDOUT)
        if proc.returncode:
            raise RuntimeError(f"{script} exited {proc.returncode} in {temp}: "+log.read_bytes()[-1300:].decode("utf8","replace"))
        runs.append(dict(script=Path(script).name,exit=proc.returncode,seconds=round(time.perf_counter()-began,3),
                         log_sha256=sha(log.read_bytes())))
        print(script,flush=True)

    run(review/"part16-video-check.py")
    run(review/"part16-video-media.py","--out","my-preview")
    assert read(base/"my-preview/media.json")==read(base/"docs/public/labs/video-selection/media.json")
    assert not (base/".references").exists()
    run(review/"part16-video-assets.py","--finite","--fetch")
    run(review/"part16-video-assets.py","--finite")
    finite={}
    for probe,flag,extra in (("timeline","--output",[]),("media","--output",[]),("videomae_c1","--output",[]),
                              ("qwen3vl_c2","--output",[]),("timesformer_c3","--out",["--runtime-only"])):
        dest=lab/"results"/("reader-"+probe)
        run(lab/(probe+"_probe.py"),*extra,flag,dest)
        result=read(base/dest/"report.json")
        assert result["passed"]
        finite[probe]=dict(cases=len(result["cases"]),rejections=len(result.get("rejections",[])))
    for folder in ("B01","B02","B03","B04","B05","B06"):
        saved=base/lab/"results/media-first-v1"/folder
        fresh=base/lab/"results/reader-media"/folder
        for path in saved.glob("decoded.*"):
            assert path.read_bytes()==(fresh/path.name).read_bytes()
    run(review/"part16-video-input.py","--out","my-inputs")
    assert read(record/"inputs.json")==read(base/"my-inputs/inputs.json")
    with np.load(record/"inputs.npz",allow_pickle=False) as old, np.load(base/"my-inputs/inputs.npz",allow_pickle=False) as new:
        assert set(new.files)==set(old.files) and all(np.array_equal(new[k],old[k]) for k in old.files)
        tensors=len(old.files)
    run(review/"part16-video-answer.py","--weights",weights,"--inputs","my-inputs","--out","my-answers","--scratch",scratch)
    answers=[]
    for old in sorted((record/"answers").glob("D02-*.json")):
        a,b=read(old),read(base/"my-answers"/old.name)
        for row in (a,b):
            assert row.pop("generation_seconds")>0
        assert a==b
        answers.append(dict(job=a["job"],tokens=a["tokens"],reference=a["view_reference"],choice=a["choice"]))
    assert len(answers)==3
    report=dict(archive_sha256=spec["sha256"],members=len(spec["members"]),commands=runs,
                equal_model_input_arrays=tensors,finite=finite,full_model_answers=answers,
                scope="Fresh extraction and network setup of all small source assets; supplied installed CPU environment, FFmpeg binaries and SHA-verified external checkpoint. Full D02; remaining D groups are designs.")
    (HERE/"part16-video-reader-check.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(tensors,finite,answers)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("archive","python","weights","scratch"):
        p.add_argument("--"+name,type=lambda s:Path(s).resolve(),required=True)
    a=p.parse_args()
    main(a.archive,a.python,a.weights,a.scratch)
