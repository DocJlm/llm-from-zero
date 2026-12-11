"""Exercise the distributed workbook in a path with CJK characters and spaces, under two local Pythons."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,read,write,digest

NAME="project-walk"
FILE=NAME+".zip"
VIEW=read(HERE/"project-walk-replay.json")["results"]
SCRIPT=Path("labs/124-research-reporting/project-walk/walk.py")


def execute(root,engine):
    def trial(*args,success=True):
        r=subprocess.run([*engine,"-I","-S","-B","-X","utf8",*args],cwd=root,capture_output=True)
        assert (r.returncode==0)==success,(args,r.stderr[-280:])
        return r.stdout if success else r.stderr

    version,bits=trial("-c","import sys,struct;print(sys.version.split()[0],struct.calcsize('P')*8)").decode().split()
    reports={}
    for part in [None,*VIEW,"all"]:
        args=["--part",part] if part else []
        output=trial(SCRIPT,*args)
        assert json.loads(output)==(VIEW if part=="all" else VIEW[part or "review"])
        reports[part or "default"]=sha256(output).hexdigest()
    assert b"Do not disable assertions" in trial("-OO",SCRIPT,success=False)
    sample=(root/SCRIPT.parent/"README.md").read_text("utf8").split("~~~python\n")[1].split("~~~")[0]
    with (root/"one.py").open("x",encoding="utf8") as f:
        f.write(sample)
    assert b"eos {'outcome': 'format_error'" in trial("one.py")
    (root/"one.py").unlink()
    return dict(python=version,bits=int(bits),output=reports,refused_optimized=True,sample=True)


def run():
    taken=[ROOT/"tmp"/f"{NAME}-{mode}-reader"/FILE for mode in ("ordinary","staged")]
    pin=read(HERE/"project-walk-bundle.json")["sha256"]
    assert all(digest(p)==pin for p in taken)
    with TemporaryDirectory() as text:
        dest=Path(text).resolve()/"四份作业 审核"
        with ZipFile(taken[1]) as z:
            assert z.testzip() is None and all(dest in (dest/k).resolve().parents for k in z.namelist())
            z.extractall(dest)
        files={p:digest(p) for p in dest.rglob("*") if p.is_file()}
        py32=subprocess.check_output(["py","-V:3.12-32","-I","-S","-B","-X","utf8","-c","import sys;print(sys.executable)"]).decode().strip()
        results=[execute(dest/NAME,[engine]) for engine in (py32,sys.executable)]
        assert results[0]["bits"]==32 and results[1]["bits"]==64
        assert results[0]["python"].startswith("3.12.") and results[1]["python"].startswith("3.13.")
        assert results[0]["output"]==results[1]["output"]
        assert files=={p:digest(p) for p in dest.rglob("*") if p.is_file()}
    report=dict(checker=digest(Path(__file__)),sha256=pin,runs=results,files_unchanged=len(files))
    write(HERE/"project-walk-python.json",report)
    print([(r["python"],r["bits"],len(r["output"])) for r in results],len(files))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    run()
