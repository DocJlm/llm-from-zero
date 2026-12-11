"""Extract the verified workbook into a temporary directory. Re-run all twenty CPU generations."""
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
    bundle = json.loads((HERE/"view-controls-bundle.json").read_bytes())
    path = ROOT/bundle["archive"]
    assert digest(path)==bundle["sha256"]
    with TemporaryDirectory(dir=ROOT/"tmp") as temp:
        root = Path(temp)/"view-controls"
        with ZipFile(path) as z:
            assert z.testzip() is None
            assert sorted(z.namelist())==sorted("view-controls/"+s for s in bundle["members"])
            for name,h in bundle["members"].items():
                assert sha256(z.read("view-controls/"+name)).hexdigest()==h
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
        move=json.loads(call("labs/194-card-points/move_point.py"))
        assert move["by_hit_count"]=={"1":8,"2":69,"3":24}
        check="labs/195-smolvlm-views/compare_views.py"
        baseline=json.loads(call(check))
        assert baseline["recovered_tensors"]==80
        raw="research/reading/smolvlm-cross-20261211"
        original=root/(raw+".json")
        data=json.loads(original.read_bytes())
        data["rows"][0]["tensors"]["input_ids"]["sha256"]="0"*64
        (root/"bad.json").write_text(json.dumps(data),encoding="utf8")
        assert "AssertionError" in call(check,"--run","bad.json",expected=False)
        args=[raw+".py","--model-dir",ROOT/".references/part16-instruction/smolvlm","--out","fresh.json"]
        s=call(*args)
        result=json.loads(call(check,"--run","fresh.json"))
        assert result==baseline and digest(root/"fresh.json")==digest(original)
        assert "Output already exists" in call(*args,expected=False)
        assert digest(root/"fresh.json")==digest(original)
        return dict(archive=digest(path),members=len(bundle["members"]),sweep=move["by_hit_count"],
                    replay=result,damaged_tensor_rejected=True,existing_file_protected=True,
                    identical_answers_file=digest(original),stdout_sha256=sha256(s.encode()).hexdigest())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=replay()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(report)
