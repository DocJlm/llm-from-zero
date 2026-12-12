"""Execute the corrected setup check and seven short CPU exercises in fresh extractions."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import shutil
import sys
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write
cases = __import__("numpy-cpu-cases")
PACK = read(HERE/"numpy-cpu-pack.json")["cases"]
PREFLIGHT = "import torch, numpy; print(torch.arange(3).numpy())"
SHORT = {
    122:["labs/122-capability-project/reader_check_v1.py --output labs/122-capability-project/results/my-reader-check"],
    149:["verify-workflow.py --data data-v1 --out workflow-check"],
    150:["verify-workflow.py --data data-v1 --out workflow-new"],
}


def unpack(data,base):
    data.mkdir()
    for n in cases.CASES:
        row = PACK[str(n)]
        url = row["archive"]
        cases.POOL[url] = row
        source = ROOT/"docs/public"/url
        assert digest(source)==row["sha256"]
        if base=="source":
            shutil.copyfile(source,data/f"{n}.zip")
        else:
            assert base.startswith("http://127.0.0.1:") and base.endswith("/llm-from-zero/")
            with urlopen(base+url,timeout=120) as response:
                assert response.status==200
                (data/f"{n}.zip").write_bytes(response.read())
        print(n,cases.obtain(n,data)[0],flush=True)


def execute(py,data,n):
    row = PACK[str(n)]
    saved = data/f"{n}.zip"
    assert digest(saved)==row["sha256"]
    _,folder,default = cases.CASES[n]
    parent = data/str(n)
    with ZipFile(saved) as z:
        for name in z.namelist():
            assert (parent/name).read_bytes()==z.read(name)
    cwd = parent if n==122 else parent/folder
    commands = SHORT.get(n,default)
    calls = []
    for cmd in [PREFLIGHT,*commands]:
        args = ["-c",cmd] if cmd==PREFLIGHT else cmd.split()
        env = {**os.environ,"OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1","CUDA_VISIBLE_DEVICES":"",
               "HF_HUB_OFFLINE":"1","PYTHONNOUSERSITE":"1"}
        env.pop("PYTHONPATH",None)
        got = subprocess.run([py,"-B","-X","utf8",*args],cwd=cwd,env=env,
                             capture_output=True,timeout=2400)
        (data/f"{n}-{len(calls)}.out").write_bytes(got.stdout)
        (data/f"{n}-{len(calls)}.err").write_bytes(got.stderr)
        calls.append(dict(command=cmd,exit_code=got.returncode,stdout=sha256(got.stdout).hexdigest(),
                          stderr_bytes=len(got.stderr)))
        print(n,cmd[:30],got.returncode,flush=True)
        if got.returncode:
            raise RuntimeError(got.stderr.decode("utf8","replace")[-1200:])
        if cmd==PREFLIGHT:
            assert got.stdout.strip()==b"[0 1 2]"
    write(data/f"{n}-commands.json",calls)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    task,work,arg,*only = sys.argv[1:]
    work = Path(work).resolve()
    if task=="extract":
        unpack(work,arg)
    else:
        assert task=="run"
        py = Path(arg).resolve(strict=True)
        for value in (list(map(int,only)) or [150,149,122,139,140,141,198]):
            if not (work/f"{value}-commands.json").exists():
                execute(py,work,value)
