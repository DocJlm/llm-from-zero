"""Extract the verified workbook into a temporary directory. Check two new Gloo ranks, all targets and the legacy measurement rows."""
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
    bundle = json.loads((HERE/"rank-shares-bundle.json").read_bytes())
    path = ROOT/bundle["archive"]
    assert digest(path)==bundle["sha256"]
    with TemporaryDirectory(dir=ROOT/"tmp") as temp:
        root = Path(temp)/"rank-shares"
        with ZipFile(path) as z:
            assert z.testzip() is None
            assert sorted(z.namelist())==sorted("rank-shares/"+s for s in bundle["members"])
            for name,h in bundle["members"].items():
                assert sha256(z.read("rank-shares/"+name)).hexdigest()==h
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
        lab="labs/193-microbatch-reduction/"
        cli=["-I","-S",lab+"rank_shares.py"]
        sample=json.loads(call(*cli,"11110000","--check"))
        assert sample["verify"]["gradients"]==9180
        assert json.loads(call(*cli,"00000000"))["rules"]=={}
        for bits in ("", "0000000", "10101210", "111111111", "００００１１１１"):
            assert "exactly eight" in call(*cli,bits,expected=False)
        run_args=[lab+"run_rank_shares.py","--out","fresh.json"]
        call(*run_args)
        assert "Choose a new file" in call(*run_args,expected=False)
        saved=root/"research/reading/rank-shares-20261211.json"
        new=root/"fresh.json"
        assert digest(new)==digest(saved)
        assert json.loads(call(*cli,"11100000","--check","fresh.json"))["verify"]==sample["verify"]
        original=json.loads(new.read_bytes())
        for k in ("grad","no_sync","local_loss","loss"):
            data=json.loads(new.read_bytes())
            r=data["cases"]["11110000"]["rules"]["positions"]
            if k=="grad":r[k][0]+=1e-3
            elif k=="local_loss":r[k][1]=1.0
            elif k=="loss":r[k]=0.
            else:r[k][1][0]=0.5
            (root/"altered.json").write_text(json.dumps(data),"utf8")
            assert "AssertionError" in call(*cli,"--check","altered.json",expected=False)
        return dict(archive=digest(path),members=len(bundle["members"]),replay=digest(saved),
                    verify=sample["verify"],invalid_masks=5,corruptions=4,existing_file_protected=True,
                    torch=original["torch"],masks=list(original["skipped"])+list(original["cases"]))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=replay()
    print(report.pop("masks")[:3],report)
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
