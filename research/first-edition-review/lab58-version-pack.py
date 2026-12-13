"""Exercise the same documented Lab58 paths in two real interpreters, retaining strict version checks."""
from hashlib import sha256
from importlib import import_module
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,read,write,digest

PACK = import_module("part11-bundle")
ARCHIVE = PACK.PUBLIC
OLD = "80b065bada69171dd6ae6565260e739ee1da96bb"
PREVIOUS = "7473fc7b646eb3de3887cc87a889a1c551ec0831a0bbeb0b2b3650952c3e0756"
SPEC = ROOT/"scripts/pages-downloads.json"
SUMS = ROOT/"docs/public/labs/archive-checksums.txt"
PAGE = ROOT/"docs/zh-cn/course/11-reinforcement/policy-gradients-from-expectations.md"
LAB = "labs/58-policy-gradient-tree"
OLD_REPORT = LAB+"/outputs/cpu-formal-v1"
NEW_REPORT = LAB+"/outputs/my-run"
TEXT = {"START.txt",LAB+"/README.md"}


def earlier():
    raw = subprocess.check_output(["git","show",OLD+":"+ARCHIVE.relative_to(ROOT).as_posix()],cwd=ROOT)
    assert sha256(raw).hexdigest()==PREVIOUS
    with ZipFile(BytesIO(raw)) as z:
        assert len(z.namelist())==167 and z.testzip() is None
        return {name.partition("/")[2]:z.read(name) for name in z.namelist()}


def compare(old,now):
    assert set(now)==set(old)
    assert {k for k,v in now.items() if v!=old[k]}==TEXT


def create():
    if digest(ARCHIVE)==PREVIOUS:
        old = earlier()
        compare(old,{**PACK.members(),"START.txt":PACK.START.encode()})
        prior = ARCHIVE.stat().st_size
        assert prior==8847374
        subprocess.run([sys.executable,"-B",str(HERE/"part11-bundle.py")],check=True)
        for file in (SPEC,SUMS):
            data = file.read_bytes()
            assert data.count(PREVIOUS.encode())==1
            data = data.replace(PREVIOUS.encode(),digest(ARCHIVE).encode())
            if file==SPEC:
                assert data.count(str(prior).encode())==1
                data = data.replace(str(prior).encode(),str(ARCHIVE.stat().st_size).encode())
            file.write_bytes(data)


def verify():
    prior = earlier()
    info = read(HERE/"part11-bundle.json")
    assert digest(ARCHIVE)==info["sha256"] and info["bytes"]==ARCHIVE.stat().st_size
    with ZipFile(ARCHIVE) as z:
        assert z.testzip() is None and len(z.namelist())==167
        assert all(n.startswith(PACK.NAME+"/") and ".." not in Path(n).parts for n in z.namelist())
        now = {name.partition("/")[2]:z.read(name) for name in z.namelist()}
        compare(prior,now)
    assert {k:sha256(v).hexdigest() for k,v in now.items()}==info["members"]
    assert now=={**PACK.members(),"START.txt":PACK.START.encode()}
    path = ARCHIVE.relative_to(ROOT/"docs/public").as_posix()
    assert [v for v in read(SPEC)["release"] if v["path"]==path]==[
        dict(path=path,sha256=digest(ARCHIVE),bytes=ARCHIVE.stat().st_size)]
    assert digest(ARCHIVE)+"  "+path in SUMS.read_text("utf8").splitlines()
    commands = [line for line in now["START.txt"].decode().splitlines() if line.startswith("python ")]
    assert len(commands)==4
    for doc in (PAGE.read_text("utf8"),now[LAB+"/README.md"].decode()):
        assert all(line in doc.splitlines() for line in commands)
        assert "3.12.10" in doc and "2.8.0+cpu" in doc
    return commands


def run():
    commands = verify()
    v = platform.python_version()
    assert v in ("3.12.10","3.12.14")
    exact = v=="3.12.10"
    with TemporaryDirectory(dir=ROOT/"tmp") as dest:
        with ZipFile(ARCHIVE) as z:
            z.extractall(dest)
        base = Path(dest)/PACK.NAME
        calls = []
        def execute(cmd,error=None):
            result = subprocess.run([sys.executable,"-B","-X","utf8",*shlex.split(cmd)[1:]],cwd=base,
                    env={**os.environ,"PYTHONNOUSERSITE":"1","CUDA_VISIBLE_DEVICES":"","OMP_NUM_THREADS":"1"},
                    capture_output=True,timeout=1200)
            if error is None:
                assert not result.returncode,(cmd,result.stderr[-850:])
            else:
                assert result.returncode and error.encode() in result.stderr,(cmd,result.stderr[-850:])
            calls.append(dict(command=cmd,exit=result.returncode,expected_message=error,
                              stdout_sha256=sha256(result.stdout).hexdigest()))
            return result.stdout
        assert execute(commands[0]).decode("utf8").strip()==v+" 2.8.0+cpu"
        execute(commands[1])
        own = json.loads(execute(commands[2]))
        assert own["status"]=="passed" and own["finite_difference_coordinates"]==18
        saved = execute(commands[3],None if exact else "Software differs from the recorded exact replay")
        if exact:
            assert json.loads(saved)==own
        a,b = [read(base/f/"report.json") for f in (OLD_REPORT,NEW_REPORT)]
        changed = sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
        assert changed==([] if exact else ["software"])
        assert b["software"]=={**a["software"],"python":v}
        for folder in [NEW_REPORT,OLD_REPORT]:
            output = LAB+"/outputs/"+folder.split("/")[-1]+"-resume-check.json"
            command = f"python {LAB}/run_lab.py --resume {folder}/fixed_tape_full_return-step1.json --resume-output {output}"
            blocked = folder==OLD_REPORT and not exact
            execute(command,"Software mismatch for exact resume check" if blocked else None)
            if blocked:
                assert not (base/output).exists()
            else:
                assert read(base/output)["step"]==b["variants"]["fixed_tape_full_return"][1]
        receipt = dict(python=v,interpreter=digest(Path(sys.executable)),driver=digest(Path(__file__)),
                       lecture=digest(PAGE),archive=digest(ARCHIVE),bytes=ARCHIVE.stat().st_size,previous=PREVIOUS,
                       unchanged=165,changed=sorted(TEXT),calls=calls,report_difference=changed,own=own,
                       historical_report=digest(base/OLD_REPORT/"report.json"),
                       new_report=digest(base/NEW_REPORT/"report.json"))
    write(HERE/f"lab58-version-python{v}.json",receipt)
    print(v,[c["exit"] for c in calls],changed)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    if "--create" in sys.argv:
        create()
        verify()
        print(digest(ARCHIVE))
    else:
        run()
