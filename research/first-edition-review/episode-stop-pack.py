"""Build the 18 interactive settings and check the earlier 11th-part ZIP member by member."""
from hashlib import sha256
from importlib import import_module
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, read, digest, write

PACK = import_module("part11-bundle")
PUBLIC = PACK.PUBLIC
SPEC = ROOT/"scripts/pages-downloads.json"
CHART = ROOT/"docs/.vitepress/theme/data/episode-stop.json"
SUMS = ROOT/"docs/public/labs/archive-checksums.txt"
LAB = "labs/59-advantage-estimators/"
NEW = {LAB+"episode_stop.py", LAB+"test_episode_stop.py"}
OLD = "b95e91675b6a19cf2f3d048e90d9d6bdd8be6de9cfb629524d8747caaf44f3a5"
BASE = "e31ed18bf8ff41a0294575300d1b646e1d9406a8"


def chart():
    raw = subprocess.check_output([sys.executable,"-B","-X","utf8",str(ROOT/LAB/"episode_stop.py"),"--all"])
    data = json.loads(raw)
    assert len(data)==18
    return (json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n").encode()


def before():
    path = PUBLIC.relative_to(ROOT).as_posix()
    blob = subprocess.check_output(["git","show",BASE+":"+path],cwd=ROOT)
    assert sha256(blob).hexdigest()==OLD
    with ZipFile(BytesIO(blob)) as archive:
        assert not archive.testzip() and len(archive.namelist())==165
        return {k.split("/",1)[1]:archive.read(k) for k in archive.namelist()}


def contents(old):
    items = PACK.members()
    items.update({"START.txt":PACK.START.encode()})
    assert set(items)-set(old)==NEW and not set(old)-set(items)
    assert {k for k,v in old.items() if items[k]!=v}=={"START.txt",LAB+"README.md"}
    return items


def expected():
    items = contents(before())
    assert CHART.read_bytes()==chart()
    info = read(HERE/"part11-bundle.json")
    assert info["sha256"]==digest(PUBLIC) and info["bytes"]==PUBLIC.stat().st_size
    localpath = PUBLIC.relative_to(ROOT/"docs/public").as_posix()
    assert [d for d in read(SPEC)["release"] if d["path"]==localpath]==[
        dict(path=localpath,bytes=info["bytes"],sha256=info["sha256"])]
    assert (info["sha256"]+"  "+localpath) in SUMS.read_text("utf8").splitlines()
    assert info["members"]=={k:sha256(v).hexdigest() for k,v in items.items()}
    with ZipFile(PUBLIC) as z:
        assert z.testzip() is None and z.namelist()==sorted(PACK.NAME+"/"+k for k in items)
        for name,raw in items.items():
            assert z.read(PACK.NAME+"/"+name)==raw
    return info


def generate():
    if digest(PUBLIC)==OLD:
        contents(before())
        CHART.write_bytes(chart())
        prev = read(HERE/"part11-bundle.json")
        assert prev["sha256"]==OLD
        subprocess.run([sys.executable,"-B",str(HERE/"part11-bundle.py")],check=True)
        new = read(HERE/"part11-bundle.json")
        assert new["sha256"]==digest(PUBLIC)
        for file in (SPEC,SUMS):
            text = file.read_bytes()
            assert text.count(OLD.encode())==1
            text = text.replace(OLD.encode(),new["sha256"].encode())
            if file==SPEC:
                assert text.count(str(prev["bytes"]).encode())==1
                text = text.replace(str(prev["bytes"]).encode(),str(new["bytes"]).encode())
            file.write_bytes(text)
    return expected()


def verify():
    info = expected()
    with TemporaryDirectory(dir=ROOT/"tmp") as temp:
        target = Path(temp)/"训练 实验"
        with ZipFile(PUBLIC) as z:
            z.extractall(target)
        home = target/PACK.NAME
        def call(*args):
            return subprocess.run([sys.executable,"-B","-X","utf8",*args],cwd=home,
                      env={**os.environ,"PYTHONNOUSERSITE":"1","PYTHONPATH":""},
                      check=True,capture_output=True,timeout=60)
        cases = read(CHART)
        assert json.loads(call(LAB+"episode_stop.py","--all").stdout)==cases
        for case in cases:
            args = ["--cap",str(case["cap"]),"--rule",case["rule"]]
            if case["separate"]:
                args.append("--separate")
            assert json.loads(call(LAB+"episode_stop.py",*args).stdout)==case
        for sep in (False,True):
            arg = ["--separate"] if sep else []
            state = json.loads(call(LAB+"episode_stop.py",*arg).stdout)
            assert state==next(r for r in cases if r["separate"]==sep and r["cap"]==3 and r["rule"]=="past")
        tests = call(LAB+"test_episode_stop.py").stderr
        assert b"Ran 6 tests" in tests and tests.rstrip().endswith(b"OK")
    record = dict(python=platform.python_version(),driver=digest(Path(__file__)),
                  builder=digest(HERE/"part11-bundle.py"),chart=digest(CHART),release=digest(SPEC),
                  archive=info["sha256"],bytes=info["bytes"],previous=OLD,unchanged=163,
                  added=sorted(NEW),members=len(info["members"]),cases=18,commands=22,tests=6)
    write(HERE/("episode-stop-python"+record["python"]+".json"),record)
    return record


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    if "--create" in sys.argv:
        print(generate()["sha256"])
    else:
        print(verify())
