"""Extract the verified workbook into a temporary directory. Test the two ways to count identical predictions."""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run, PIPE, STDOUT
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import os
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def replay():
    bundle = json.loads((HERE/"probe-types-bundle.json").read_bytes())
    path = ROOT/bundle["archive"]
    assert digest(path)==bundle["sha256"]
    with TemporaryDirectory(dir=ROOT/"tmp") as temp:
        root = Path(temp)/"probe-types"
        with ZipFile(path) as z:
            assert z.testzip() is None
            assert sorted(z.namelist())==sorted("probe-types/"+s for s in bundle["members"])
            for name,h in bundle["members"].items():
                assert sha256(z.read("probe-types/"+name)).hexdigest()==h
            z.extractall(temp)
        for name,h in bundle["members"].items():
            assert digest(root/name)==h
            if name!="START.txt":
                assert digest(ROOT/name)==h
        def call(*args, expected=True):
            env=dict(os.environ,HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",TOKENIZERS_PARALLELISM="false")
            r=run([sys.executable,"-B","-X","utf8",*args],cwd=root,env=env,stdout=PIPE,stderr=STDOUT)
            s=r.stdout.decode("utf8",errors="replace")
            if expected!=(r.returncode==0):
                raise RuntimeError(s[-1000:])
            return s
        app="research/reading/probe-types-20261211.py"
        cache=root/".references/hewitt-control-20261211"
        assert "FileNotFoundError" in call(app,"--out","no-inputs.json",expected=False)
        assert not cache.exists()
        call(app,"--fetch","--out","new.json")
        call(app,"--out","offline.json")
        assert "Choose a new report" in call(app,"--out","new.json",expected=False)
        old=root/"research/reading/probe-types-20261211.json"
        assert digest(root/"new.json")==digest(old)==digest(root/"offline.json")
        records={k.name:dict(sha256=digest(k),size=k.stat().st_size) for k in cache.rglob("*") if k.is_file()}
        assert len(records)==4
        (cache/"data/en_ewt-ud-dev.conllu").write_bytes(b"bad")
        assert "AssertionError" in call(app,"--out","broken.json",expected=False)
        assert not (root/"broken.json").exists()
        return dict(archive=digest(path),members=len(bundle["members"]),two_replays=digest(old),
                    received=records,corrupt_input_rejected=True,existing_file_protected=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=replay()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(report)
