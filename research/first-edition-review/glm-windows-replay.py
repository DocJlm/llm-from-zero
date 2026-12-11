"""Replay the shipped material outside the tree. Check reads, restart identity and rejection cases."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,read,write,digest

cpu = ROOT/".venv-dense/Scripts/python.exe"
gloo = ROOT/".references/part17-small-lm/win271/Scripts/python.exe"
lab = "labs/126-glm-blank-infilling/short_cpu/"


def check_zip(work,archive):
    meta=read(HERE/"glm-windows-bundle.json")
    assert digest(archive)==meta["sha256"]
    with ZipFile(archive) as z:
        assert z.testzip() is None
        assert sorted(z.namelist())==sorted("glm-windows/"+s for s in meta["members"])
        z.extractall(work)
    dest=work/"glm-windows"
    for name,h in meta["members"].items():
        assert digest(dest/name)==h
        if name!="START.txt":
            assert digest(ROOT/name)==h
    return dest


def call(cwd,python,args,match=None):
    done=subprocess.run([str(python),"-B","-X","utf8",*args],cwd=cwd,capture_output=True)
    if match is None:
        if done.returncode:
            raise ValueError(done.stderr.decode("utf-8",errors="replace")[-1800:])
    else:
        assert done.returncode!=0 and match in done.stderr, done.stderr[-900:]
    return done.stdout.decode("utf8")


def test(work):
    meta=read(HERE/"glm-windows-bundle.json")
    cwd=check_zip(work,ROOT/meta["archive"])
    report={}
    call(cwd,cpu,[lab+"verify_plan.py"])
    reader=["-I","-S",lab+"read_runs.py"]
    call(cwd,cpu,reader)
    fresh=[]
    for mode,source,key,python in [("train",lab+"short_train.py","windows",cpu),
                                  ("cache","labs/128-chatglm-context-budget/cache_steps.py","cache",cpu),
                                  ("pair",lab+"two_replicas.py","replicas",gloo)]:
        file="new-"+mode+".json"
        args=[source,"--out",file]
        call(cwd,python,args)
        h=digest(cwd/file)
        assert h==digest(cwd/("research/reading/glm-"+key+"-20261211.json"))
        call(cwd,python,args,b"Use a new output file")
        assert h==digest(cwd/file)
        report[mode]=h
        fresh.extend(["--"+mode,file])
        print(mode,h,flush=True)
    for seed in (17,29,43):
        for i in range(1,9):
            call(cwd,cpu,reader+fresh+["--seed",str(seed),"--window",str(i)])
    for key in ("train","pair","cache"):
        row=read(cwd/("new-"+key+".json"))
        if key=="train":
            row["runs"]["17"]["baseline"]["steps"][0]["D"]+=1
        elif key=="pair":
            row["rows"][0]["local_targets"].reverse()
        else:
            row["rows"][0]["steps"][2]["cached"]+=1
        write(cwd/"bad.json",row)
        call(cwd,cpu,reader+["--"+key,"bad.json"],b"AssertionError")
    code="""import sys
sys.path.insert(0,sys.argv[1])
from short_train import identity,restore
for field in ("plan","track","step","targets","offset","seed","code"):
    row=identity(17,"egs",4)
    row[field]=None
    try:
        restore({"identity":row},17,"egs")
    except ValueError as err:
        assert "identity mismatch" in str(err)
    else:
        raise AssertionError(field)
"""
    call(cwd,cpu,["-I","-c",code,lab])
    return dict(archive=meta["sha256"],members=len(meta["members"]),same_bytes=report,
                selections=24,refused_overwrites=3,refused_corruptions=3,refused_identity_changes=7)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with TemporaryDirectory() as temp:
        result=test(Path(temp))
        write(Path(__file__).with_suffix(".json"),result)
        print(result)
