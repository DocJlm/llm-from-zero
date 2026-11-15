"""Verify a downloaded Lab109 reader package in a fresh directory with a separate CPU environment."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import torch


def read(path):
    return json.loads(path.read_bytes())


def check(a):
    here=Path(__file__).resolve().parent
    manifest=read(here/"part16-latent-gates-bundle.json")
    assert hashlib.sha256(a.archive.read_bytes()).hexdigest()==manifest["sha256"]
    wheels=a.wheels.resolve()
    with TemporaryDirectory(prefix="llm0-latent-g-") as tmp:
        root=Path(tmp)
        with ZipFile(a.archive) as z:
            prefix="latent-construction/"
            assert sorted(z.namelist())==sorted(prefix+k for k in manifest["members"])
            for k,expected in manifest["members"].items():
                data=z.read(prefix+k)
                assert hashlib.sha256(data).hexdigest()==expected
                file=(root/k).resolve()
                assert file.is_relative_to(root)
                file.parent.mkdir(parents=True,exist_ok=True)
                file.write_bytes(data)
        lab=Path("labs/109-latent-image-generation")
        def saved(*args):
            result=subprocess.check_output([sys.executable,"-B","-X","utf8",str(lab/"a_read_evidence.py"),*args],cwd=root)
            return json.loads(result)
        groups=saved()
        example=saved("--group","evaluation","--case","1")
        assert sum(g["saved_checks"] for g in groups["groups"])==121 and len(groups["groups"])==9
        assert groups["new_numerical_checks"]==groups["models_run"]==0 and example["saved_case"]["passed"]
        gates={}
        reused={}
        layouts=read(root/lab/"b-layout-v1.json")["models"]
        for job in ("G-AE","G-KL","G-VQ","G-PIX-denoiser","G-LAT-denoiser"):
            subprocess.run([sys.executable,"-B","-X","utf8",str(lab/"b_gate.py"),"--job",job,
                            "--wheels",str(wheels),"--out",job],cwd=root,check=True)
            actual=root/job
            original=root/"research/first-edition-review/part16-latent-gates"/job
            report=read(actual/"report.json")
            baseline=read(original/"report.json")
            for key in ("controls","terms","output_sha256","parameters","tensors","parameter_checks","loss","source_rows"):
                assert report[key]==baseline[key],(job,key)
            state=torch.load(actual/"model.pt",map_location="cpu",weights_only=True)
            old=torch.load(original/"model.pt",map_location="cpu",weights_only=True)
            assert state.keys()==old.keys() and all(torch.equal(v,old[k]) for k,v in state.items())
            with np.load(actual/"probe.npz") as x,np.load(original/"probe.npz") as y:
                assert x.files==y.files and all(np.array_equal(x[k],y[k]) for k in x.files)
                if job=="G-VQ":
                    vectors=x["encoded"].transpose(0,2,3,1).astype(np.float64)
                    codebook=state["codebook.weight"].numpy().astype(np.float64)
                    distances=np.square(vectors[:,:,:,None,:]-codebook).sum(axis=-1)
                    assert np.array_equal(distances.argmin(axis=-1),x["indices"])
                    assert np.bincount(x["indices"].ravel(),minlength=64).tolist()==report["controls"]["code_counts"]
                gates[job]=dict(parameters=report["parameters"],checked_gradients=len(report["parameter_checks"]),
                                matched_arrays=len(x.files),updates=report["optimizer_updates"])
            for key,value in state.items():
                group="first_stage" if job in ("G-AE","G-KL","G-VQ") else "denoiser"
                row=next(v for v in layouts[report["route"]]["variables"] if v["name"]==key)
                identity=(group,key,tuple(value.shape),row["initialization"],row.get("fan_in"))
                digest=hashlib.sha256(value.numpy().tobytes()).hexdigest()
                if identity in reused:assert reused[identity]==digest
                reused[identity]=digest
        return dict(archive_sha256=manifest["sha256"],members=len(manifest["members"]),saved_groups=9,
                    saved_checks_indexed=121,arithmetic_checks_reexecuted=0,gates=gates,independent_vq_choices=128)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("archive","wheels","out"):p.add_argument("--"+name,required=True,type=Path)
    a=p.parse_args()
    result=check(a)
    a.out.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result)
