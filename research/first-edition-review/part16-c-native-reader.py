"""Reproduce the twelve C02 slots from the browser download in a fresh reader directory."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(a):
    here=Path(__file__).resolve().parent
    manifest=read(here/"part16-c-native-bundle.json")
    assert sha(a.archive)==manifest["sha256"]
    assets=a.inputs.resolve()
    wheels=a.wheels.resolve()
    with TemporaryDirectory(prefix="llm0-c-native-") as tmp:
        root=Path(tmp)
        with ZipFile(a.archive) as z:
            prefix="cifar-native-sampling/"
            assert sorted(z.namelist())==sorted(prefix+k for k in manifest["members"])
            for k,h in manifest["members"].items():
                data=z.read(prefix+k)
                assert hashlib.sha256(data).hexdigest()==h
                path=(root/k).resolve()
                assert path.is_relative_to(root)
                path.parent.mkdir(exist_ok=True,parents=True)
                path.write_bytes(data)
        calls=[]
        def run(script,*args,expected=0):
            cmd=["labs/108-image-diffusion/"+script,*map(str,args)]
            result=subprocess.run([sys.executable,"-B","-X","utf8",*cmd],cwd=root)
            if result.returncode!=expected:raise RuntimeError(f"{script}: {result.returncode}, expected {expected}")
            calls.append(dict(script=script,exit=result.returncode))

        run("c_fetch.py","--group","inputs","--out",assets)
        run("c_fetch.py","--group","wheels","--out",wheels)
        run("c_preflight.py","--assets",assets,"--clean-source",assets/"cleanfid","--wheels",wheels,"--out","my-gate")
        base=root/"research/first-edition-review/part16-c-native"
        gate=root/"my-gate"
        for name in ("unet-epsilon.npy","test-00000-features.npy","wheels.json"):
            assert sha(gate/name)==sha(base/"C01-assets"/name)
        control=read(base/"C01-assets/report.json")
        fresh=read(gate/"report.json")
        for k in ("weight_sha256","dataset","feature","environment","loading_info"):
            assert control[k]==fresh[k],k
        # The native loader records its local path and an unordered set of defaulted field names.
        old=dict(control["resolved_config"])
        new=dict(fresh["resolved_config"])
        assert Path(new.pop("_name_or_path")).resolve()==assets/"model"
        assert Path(old.pop("_name_or_path")).name=="model"
        assert sorted(old.pop("_use_default_values"))==sorted(new.pop("_use_default_values"))
        assert old==new
        (root/"my-samples").mkdir()
        slots=[]
        interrupted=None
        for route in ("ddpm1000","ddim100","ddim50"):
            job="C02-"+route
            options=["--job",job,"--assets",assets,"--gate","my-gate","--out","my-samples/"+job]
            if route=="ddpm1000":
                run("c_sample.py",*options,"--stop-at-step","7",expected=2)
                folder=root/"my-samples"/job
                assert read(folder/"report.json")["status"]=="interrupted"
                with np.load(folder/"slot-00.partial.npz") as f:
                    trace=json.loads(f["trace"].tobytes())
                    reference=read(base/"samples"/job/"slot-00/trace.json")
                    assert trace==reference[:7]
                    interrupted=dict(steps=len(trace),next_code=reference[7]["t"],rng_sha256=hashlib.sha256(f["rng"].tobytes()).hexdigest())
                options+=["--resume"]
            run("c_sample.py",*options)
            for i in range(4):
                name=f"slot-{i:02d}"
                generated=root/"my-samples"/job/name
                original=base/"samples"/job/name
                assert sha(generated/"trace.json")==sha(original/"trace.json")
                assert sha(generated/"image.png")==sha(original/"image.png")
                with np.load(generated/"states.npz") as x,np.load(original/"states.npz") as y:
                    assert sorted(x.files)==sorted(y.files)
                    for k in x.files:assert x[k].dtype==y[k].dtype and np.array_equal(x[k],y[k]),(job,i,k)
                    slots.append(dict(job=job,slot=i,arrays=len(x.files),steps=len(read(generated/"trace.json")),
                                      pixel_sha256=read(generated/"report.json")["pixel_sha256"]))
        run("c_nearest.py","--cifar",assets/"cifar-10-binary.tar.gz","--record","my-samples",
            "--out","my-nearest.json","--pairs","my-pairs.png")
        assert read(root/"my-nearest.json")==read(base/"nearest.json")
        return dict(archive_sha256=manifest["sha256"],members=len(manifest["members"]),calls=calls,
                    independent_environment=True,python=sys.version.split()[0],wheel_count=len(read(gate/"wheels.json")),
                    feature_and_unet_probes_identical=True,stochastic_resume=interrupted,
                    slots=slots,matched_steps=sum(s["steps"] for s in slots),matched_arrays=sum(s["arrays"] for s in slots),
                    matched_nearest_rows=24,reference_rows=50000)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("archive","inputs","wheels","out"):p.add_argument("--"+name,required=True,type=Path)
    a=p.parse_args()
    result=replay(a)
    a.out.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result["matched_steps"],result["matched_arrays"])
