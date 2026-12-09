"""Run only authored CPU checks from unpacked copies after matching each Python source."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
from part17_reader_zip import ROOT,write,digest

TASKS={
    "card-ballots":("180-card-ballots",["run.py --k 3 --rule first","run.py --k 3 --rule vote","check.py"]),
    "stock-infilling":("164-stock-infilling",["verify.py reference-run","run.py --out my-run","verify.py my-run"]),
    "repair-submissions":("165-repair-submissions",["run.py --out my-run.json","verify.py my-run.json"]),
    "proof-contract":("166-proof-contract",["inspect_run.py reference"]),
    "speaker-assignment":("172-speaker-assignment",["run.py --case one-turn-moved","run.py --case merged","check.py"]),
    "stream-tail":("170-stream-tail",["check.py","run.py --samples 9001 --delay 480 --packet uneven",
                                       "run.py --samples 9001 --delay 480 --packet uneven --extend"]),
    "seed-code":("34-data-pipeline/seed-code-companion-v1",["run.py --out results/my-run","verify_saved.py results/my-run"]),
    "stable-diffcoder":("52-diffusion-language/stable-block-companion-v1",
                        ["test_cases.py","run.py --out results/my-run","verify_saved.py results/my-run"]),
    "cola":("52-diffusion-language/cola-companion-v1",["run.py --output my-run","verify_saved.py my-run","checks.py"]),
    "proof-search":("63-answer-verifiers/proof-search-v1",["run.py --out outputs/my-run","verify_saved.py outputs/my-run"])
}


def study(key,lab,commands):
    archive,=(ROOT/"docs/public/labs"/key).glob("*.zip")
    with TemporaryDirectory() as folder, ZipFile(archive) as z:
        wd=Path(folder).resolve()
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
        checked={}
        for name in z.namelist():
            file=(wd/name).resolve()
            assert file.is_relative_to(wd) and not name.endswith("/")
            data=z.read(name)
            if file.suffix==".py":
                assert data==(ROOT/"labs"/lab/file.name).read_bytes(),(key,name)
                checked[name]=sha256(data).hexdigest()
            file.parent.mkdir(exist_ok=True,parents=True)
            with file.open("xb") as f:
                f.write(data)
        assert checked
        if (wd/archive.stem).is_dir():
            wd/=archive.stem
        runs=[]
        for cmd in commands:
            p=subprocess.run([sys.executable,"-B","-X","utf8",*cmd.split()],cwd=wd,
                             capture_output=True,timeout=400)
            raw=p.stdout+p.stderr
            message=raw.decode("utf8","replace").replace(str(wd),"<unpacked>")
            if p.returncode:
                raise RuntimeError((key,cmd,message[-650:]))
            runs.append(dict(command=cmd,exit=p.returncode,bytes=len(raw),output_sha256=sha256(raw).hexdigest(),
                             excerpt=message.strip()[:220]))
        print(key,len(runs),message.strip()[-100:],flush=True)
        return dict(key=key,path=archive.relative_to(ROOT).as_posix(),sha256=digest(archive),python_files=checked,runs=runs)


if __name__=="__main__":
    assert __debug__
    results=[study(key,*args) for key,args in TASKS.items()]
    write(Path(__file__).with_suffix(".json"),dict(
        scope="临时解压课程发布包后先逐份比对 Python 源码，再执行列明的本地命令。票夹实验只核已有记录，没有另跑 Lean。未训练上游模型。",
        python=sys.version.split()[0],packages=results,commands=sum(len(r["runs"]) for r in results)))
