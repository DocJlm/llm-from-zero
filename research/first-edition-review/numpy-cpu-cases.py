"""Check whether the reader CPU steps reach NumPy with no NumPy wheel in a fresh venv."""
from hashlib import sha256
import json
import os
from pathlib import Path,PurePosixPath
import subprocess
import sys
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

INDEX = HERE/"gate-restart-downloads.json"
POOL = {r["path"]:r for r in read(INDEX)["files"]}
CASES = {
    122: ("122-capability-project","labs/122-capability-project",["import torch,cpu_model_v1 as m;print(m.tensor_digest({'a':torch.arange(3)}))"]),
    139: ("139-workflow-selection","",["build-data.py --output my-data","export-requests.py --data my-data --output my-requests",
                                      "check-model.py --requests my-requests/requests.jsonl --output my-model-check"]),
    140: ("140-sparse-blocks","140-sparse-blocks",["build-data.py --output my-data","check-model.py --data my-data --output my-model-check"]),
    141: ("141-av-layout","141-av-layout",["build-data.py --output my-data","check-model.py --data my-data --output my-model-check"]),
    149: ("149-index-reuse","149-index-reuse",["import torch,cache;print(cache.tensor_sha(torch.arange(3)))"]),
    150: ("150-faithful-cells","",["import torch,checkpoint;print(checkpoint.identity(torch.arange(3)))"]),
    198: ("answer-windows","answer-windows",["labs/198-answer-windows/train_cards.py --seed 11 --layout center --out my-center-11"]),
}


def obtain(n, work):
    prefix,folder,commands=CASES[n]
    urls=[u for u in POOL if u.startswith("labs/"+prefix+"/")]
    if n==140:
        urls=[u for u in urls if u.endswith("-v2.zip")]
    assert len(urls)==1,urls
    url,=urls
    saved=work/f"{n}.zip"
    if not saved.exists():
        with urlopen("http://127.0.0.1:4315/llm-from-zero/"+url,timeout=90) as r:
            assert r.status==200
            data=r.read()
        assert sha256(data).hexdigest()==POOL[url]["sha256"]
        with saved.open("xb") as f:
            f.write(data)
    assert digest(saved)==digest(ROOT/"docs/public"/url)==POOL[url]["sha256"]
    parent=work/str(n)
    parent.mkdir()
    with ZipFile(saved) as z:
        assert z.testzip() is None
        for key in z.namelist():
            p=PurePosixPath(key)
            assert p.parts and not p.is_absolute() and ".." not in p.parts and p.as_posix()==key
            assert not any(c in key for c in "\\:\0")
            path=parent/key
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as f:
                f.write(z.read(key))
    return url, parent/folder, commands


def run(py,cwd,args):
    env = {**os.environ,"OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1","CUDA_VISIBLE_DEVICES":"",
           "HF_HUB_OFFLINE":"1","PYTHONNOUSERSITE":"1"}
    env.pop("PYTHONPATH",None)
    return subprocess.run([py,"-B","-X","utf8",*args],cwd=cwd,env=env,capture_output=True,timeout=360)


def evaluate(root,mode):
    assert mode in ("torch","plus")
    py=root/"dependencies/Scripts/python.exe"
    data=root/("probe-"+mode)
    data.mkdir()
    probe=run(py,data,["-c","import sys,platform,importlib.metadata as m,json;print(json.dumps(dict(python=platform.python_version(),packages={d.name:d.version for d in m.distributions()})))"])
    info=json.loads(probe.stdout)
    assert info["packages"]["torch"]=="2.9.1+cpu" and (("numpy" in info["packages"])==(mode=="plus"))
    results={}
    print(mode,info,flush=True)
    for n in CASES:
        url,cwd,commands=obtain(n,data)
        checks=[]
        for cmd in commands:
            args=["-c",cmd] if cmd.startswith("import ") else cmd.split()
            got=run(py,cwd,args)
            stderr=got.stderr.decode("utf8","replace").strip().splitlines()
            checks.append(dict(cmd=cmd,code=got.returncode,stdout_sha256=sha256(got.stdout).hexdigest(),
                               failure=stderr[-1] if got.returncode and stderr else None))
            print(n,cmd[:22],checks[-1]["code"],checks[-1]["failure"],flush=True)
            if got.returncode:
                (data/f"{n}.log").write_bytes(got.stderr)
                break
        results[str(n)]=dict(path=url,sha256=POOL[url]["sha256"],calls=checks)
        write(data/"runs.json",dict(env=info,results=results))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    evaluate(Path(sys.argv[1]).resolve(strict=True),sys.argv[2])
