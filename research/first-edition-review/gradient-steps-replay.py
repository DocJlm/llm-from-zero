"""Extract the verified workbook into a temporary directory. Re-run both the pipeline and the optimizer steps."""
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
    bundle = json.loads((HERE/"gradient-steps-bundle.json").read_bytes())
    path = ROOT/bundle["archive"]
    assert digest(path)==bundle["sha256"]
    with TemporaryDirectory(dir=ROOT/"tmp") as temp:
        root = Path(temp)/"gradient-steps"
        with ZipFile(path) as z:
            assert z.testzip() is None
            assert sorted(z.namelist())==sorted("gradient-steps/"+s for s in bundle["members"])
            for name,h in bundle["members"].items():
                assert sha256(z.read("gradient-steps/"+name)).hexdigest()==h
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
        math=["-I","-S",lab+"step_math.py"]
        prior="research/reading/microbatch-steps-20261211/"
        def scalar(*args):
            return json.loads(call(*math,*args))
        one=scalar("11100011")
        assert one["flip"]==[3,4]
        both=scalar("01011101","--sweep")
        summary=both["summary"]
        assert summary["nonempty"]==255 and summary["negative"]==summary["both_others_rise"]==["01011101","11000100"]
        assert summary["equal"]==95 and summary["signs"]==90
        record=scalar("--trace","adamw","--check",prior+"updates.json")
        for bits in ("00000000","","1001","00110010x","12011111","００１１００１１"):
            error=call(*math,bits,expected=False)
            assert "No active targets" in error or "exactly eight" in error
        candidate=json.loads((root/(prior+"updates.json")).read_bytes())
        candidate["runs"]["adamw/all/partial/sum"][1]["v"][5]+=0.01
        (root/"changed.json").write_text(json.dumps(candidate),encoding="utf8")
        assert "AssertionError" in call(*math,"--check","changed.json",expected=False)
        args=[lab+"step_torch.py","--output","fresh"]
        call(*args)
        assert "Output already exists" in call(*args,expected=False)
        files={}
        for name in ("cross_plan.json","pipeline.json","updates.json"):
            files[name]=digest(root/"fresh"/name)
            assert files[name]==digest(root/prior/name),name
        assert scalar("--check","fresh/updates.json")["replay"]==record["replay"]
        new=json.loads((root/"fresh/pipeline.json").read_bytes())
        cross=[r for r in new["runs"] if r["mask"]=="cross"]
        assert len(cross)==6
        for row in cross:
            n={"token_mean":0,"micro_mean":1,"sum_micro_means":1}[row["objective"]]
            factor=4 if row["objective"]=="sum_micro_means" else 1
            gradient=[g for stage in row["stages"] for w in stage["gradient"] for g in w]
            assert len(gradient)==12
            assert max(abs(x-y*factor) for x,y in zip(gradient,both["gradients"][n]))<2e-14
            assert abs(row["logged_mean"]-both["before"][n])<2e-14
        return dict(archive=digest(path),members=len(bundle["members"]),sweep=summary,
                    fresh_files=files,controls=len(cross),replay=record["replay"],invalid_masks=6,
                    changed_moment_rejected=True,existing_folder_protected=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=replay()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(report)
