"""Reopen the changed reader archive, rerun the eleven-part commands and compare saved and fresh evidence."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT, HERE, digest, read, write

PRIOR = HERE/"part11-archives.json"
ARCHIVE = ROOT/"docs/public/labs/reinforcement-experiments/reinforcement-experiments.zip"
PLAN = read(HERE/"episode-stop-python3.12.14.json")


def changed(fresh,saved):
    assert fresh.keys()==saved.keys()
    return sorted(k for k in fresh if fresh[k]!=saved[k])


def checkpoint_pair(root,fresh,prior,field):
    import torch
    scope = {"main_last":"main","resumed_last":"resumed"}[field]
    paths = []
    for tag,entry in [("my-run",fresh[field]),("reference-v1",prior[field])]:
        path = root/"labs/65-small-reward-training/results"/tag/scope/"last.pt"
        assert entry==dict(path=path.relative_to(root).as_posix(),bytes=path.stat().st_size,sha256=digest(path))
        paths.append(path)
    def equal(x,y):
        assert type(x) is type(y)
        if isinstance(x,torch.Tensor):
            assert x.dtype==y.dtype and x.shape==y.shape and torch.equal(x,y)
            return 1
        if isinstance(x,dict):
            assert x.keys()==y.keys()
            return sum(equal(x[k],y[k]) for k in x)
        if isinstance(x,(tuple,list)):
            return sum(equal(i,j) for i,j in zip(x,y,strict=True))
        assert x==y
        return 0
    tensors = equal(*(torch.load(p,map_location="cpu",weights_only=True) for p in paths))
    assert tensors>0
    return dict(tensor_leaves=tensors,reference=prior[field],byte_identical=digest(paths[0])==digest(paths[1]))


def main():
    assert platform.python_version()=="3.12.10", "Use the exact Lab58 interpreter for its saved report."
    assert digest(ARCHIVE)==PLAN["archive"]
    assert digest(PRIOR)=="b2569c93ccc8a7a51f550d5499be49eca947cbb3b23fb30cfef8cafe9eac23ca"
    previous = read(PRIOR)
    assert previous["archive_sha256"]==PLAN["previous"]
    results = {}
    with TemporaryDirectory(dir=ROOT/"tmp") as temp:
        with ZipFile(ARCHIVE) as z:
            assert not z.testzip()
            z.extractall(temp)
        base = Path(temp)/"reinforcement-experiments"
        for name,sha in read(HERE/"part11-bundle.json")["members"].items():
            assert digest(base/name)==sha
        def run(command):
            args = command.split()
            done = subprocess.run([sys.executable,"-B","-X","utf8",*args],cwd=base,
                 capture_output=True,timeout=1200,env={**os.environ,"PYTHONNOUSERSITE":"1","OMP_NUM_THREADS":"1",
                                                     "MKL_NUM_THREADS":"1","CUDA_VISIBLE_DEVICES":""})
            if done.returncode:
                raise RuntimeError((command,(done.stderr+done.stdout).decode("utf8","replace")[-1600:]))
            return dict(command=command,exit=done.returncode,stdout_sha256=sha256(done.stdout).hexdigest(),
                        stderr_sha256=sha256(done.stderr).hexdigest())
        for n in [59,58,60,61,62,63,64,65]:
            lab, = (base/"labs").glob(f"{n}-*")
            calls = [run(r["command"]) for r in previous["commands"][str(n)]]
            if n!=65:
                old = {59:"cpu-formal-v2",64:"formal-v1"}.get(n,"cpu-formal-v1")
                a,b = (lab/"outputs"/path/"report.json" for path in ["my-run",old])
                new,ref = read(a),read(b)
                diff = changed(new,ref)
                print(n,len(calls),diff,flush=True)
                assert set(diff)<={"command","finished_utc","started_utc","python","software","execution",
                                   "sources","generation_sources","provenance","completed_utc","context"},diff
                results[n] = dict(calls=calls,changed_fields=diff,same_fields=sorted(set(new)-set(diff)),
                                  new_report=digest(a),reference=digest(b))
            else:
                out = lab/"results"
                fresh,prior = out/"my-run",out/"reference-v1"
                diffs = {}
                for kind in ["main","resumed"]:
                    a,b = [read(p/kind/"report.json") for p in (fresh,prior)]
                    diff = changed(a,b)
                    assert set(diff)<= {"execution"},diff
                    diffs[kind]=dict(changed=diff,execution=changed(a["execution"],b["execution"]))
                a,b = [read(p/"checks/final-report.json") for p in (fresh,prior)]
                assert a["test"]==b["test"] and a["total_counts"]==b["total_counts"]
                fields = ["main_last","resumed_last"]
                assert changed(a["selection"],b["selection"])==fields
                blobs = {key:checkpoint_pair(base,a["selection"],b["selection"],key) for key in fields}
                assert all(row["execution"]==["elapsed_seconds"] for row in diffs.values()),diffs
                assert a["selection"]["selected_outer"]==0 and len(a["checks"])==12
                results[n]=dict(calls=calls,changes=diffs,selection=a["selection"],counts=a["total_counts"],
                              test_equal=True,checkpoints=blobs,checks=len(a["checks"]),environment=a["main_execution"]["environment"])
                print(n,len(calls),diffs,flush=True)
    report=dict(archive=digest(ARCHIVE),driver=digest(Path(__file__)),previous=digest(PRIOR),
                interpreter_sha256=digest(Path(sys.executable)),python=platform.python_version(),
                commands=sum(len(row["calls"]) for row in results.values()),labs=results)
    write(HERE/"episode-stop-regression.json",report)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main()
