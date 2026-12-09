"""Publish the two original labs only, preserving relative paths and byte hashes."""
import json
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,read,write,digest
from part16_reader_archive import pack

NAME = "gpt-protocols"
INDEX = HERE/(NAME+"-bundle.json")
DEST = ROOT/"docs/public/labs"/NAME/(NAME+".zip")
EARLY = "labs/29-gpt-early"
OSS = "labs/26-gpt-oss"
START = """GPT 两组实验
解压后进入本文件所在目录。在这里打开终端，可先用 Python 3.12 的标准库复核保存的结果。
python -B -X utf8 labs/29-gpt-early/mod7/review.py
python -B -X utf8 labs/26-gpt-oss/review_scoring.py

请先读 labs/29-gpt-early/README.md 和 labs/26-gpt-oss/README.md。
选做训练见 labs/29-gpt-early/mod7/README.md，另需安装 PyTorch 和 NumPy，训练权重不随包分发。
选做 GPT-2 重新分词需要自备对应的官方分词源码和数据，默认离线复算不用这些文件。
包里没有官方模型、评测题或访问密钥。来源和许可见 LICENSE.md、THIRD_PARTY_NOTICES.md 及各实验的来源说明。
"""


def build():
    tracked = subprocess.check_output(["git","ls-files","--",EARLY,OSS],cwd=ROOT,encoding="utf8").splitlines()
    members = sorted(set(tracked) | {"LICENSE.md","THIRD_PARTY_NOTICES.md",
                     OSS+"/review_scoring.py",OSS+"/extracted-examples.json"})
    paths = [ROOT/n for n in members]
    assert all(f.suffix in (".md",".json",".txt",".py") and not f.is_symlink() for f in paths)
    pack(NAME,DEST,paths,START,INDEX)


def replay(file,refit_python=None):
    manifest = read(INDEX)
    assert manifest["sha256"]==digest(file)
    with TemporaryDirectory() as tmp, ZipFile(file) as z:
        from pathlib import Path
        cwd = Path(tmp).resolve()
        assert z.testzip() is None
        assert sorted(z.namelist())==sorted(NAME+"/"+n for n in manifest["members"])
        for name,h in manifest["members"].items():
            target=(cwd/name).resolve()
            assert target.is_relative_to(cwd)
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(z.read(NAME+"/"+name))
            assert digest(target)==h
            if name!="START.txt":
                assert digest(ROOT/name)==h
        def run(*args,python=sys.executable,refuse=False):
            p=subprocess.run([str(python),"-B","-X","utf8",*args],cwd=cwd,capture_output=True,timeout=180)
            if refuse:
                assert p.returncode!=0
            elif p.returncode:
                raise RuntimeError(p.stderr.decode("utf8","replace")[-900:])
            return (p.stdout+p.stderr).decode("utf8","replace")
        tests={}
        for name,n in [(EARLY+"/check_examples.py",19),(OSS+"/check_examples.py",18),
                       (EARLY+"/mod7/check_plan.py",4)]:
            s=run(name)
            assert f"Ran {n} tests" in s and s.rstrip().endswith("OK"),s[-500:]
            tests[name]=n
        run(EARLY+"/verify_results.py")
        original=read(cwd/EARLY/"outputs/formal-20260920/report.json")
        fresh=json.loads(run(EARLY+"/early_gpt.py"))
        assert dict(fresh,python=original["python"])==original
        summary=json.loads(run(OSS+"/gpt_oss_evidence.py"))
        assert summary["row_padding_bytes"]==68 and summary["sink_extreme"]["output"]==2
        short=OSS+"/gpt_oss_evidence.py"
        options=["--tokens","4096","--batch","2","--kv-bytes","2","--output","labs/runs/gpt-oss-short"]
        run(short,*options)
        saved=cwd/"labs/runs/gpt-oss-short/report.json"
        caches=[m["cache"] for m in read(saved)["models"]]
        assert [c["reference_full_allocation_gib"] for c in caches]==[0.5625,0.375]
        assert [c["hypothetical_rolling_gib"] for c in caches]==[0.2900390625,0.193359375]
        old=digest(saved)
        assert "already exists" in run(short,*options,refuse=True) and digest(saved)==old
        scoring=json.loads(run(OSS+"/review_scoring.py"))
        assert [scoring[k]["per_attempt"] for k in ("saved_extractor","single_box","second_trace","unequal_attempts")]==[0.5,0.125,0.25,0.25]
        assert scoring["second_trace"]["any_hit"]==1 and scoring["unequal_attempts"]["per_question"]==0.5
        verifier=EARLY+"/mod7/review.py"
        run(verifier,"--save","review.json")
        metrics=read(cwd/"review.json")
        result=read(HERE/"gpt-protocols-results.json")
        assert metrics["split_metrics"]==result["metrics"]
        assert [r for r in metrics["task_metrics"] if r["split"]=="test"]==result["tasks"]
        assert metrics["baselines"]==result["baselines"]
        old=digest(cwd/"review.json")
        assert "FileExistsError" in run(verifier,"--save","review.json",refuse=True)
        assert digest(cwd/"review.json")==old
        refit=None
        if refit_python:
            run(EARLY+"/mod7/fit.py","--out","own","--seed","11",python=refit_python)
            run(verifier,"own",python=refit_python)
            refit=read(cwd/"own/11/receipt.json")
            reference=read(cwd/EARLY/"mod7/reference/11/receipt.json")
            for key in ("init_sha256","before","after","scores_sha256","losses_sha256"):
                assert refit[key]==reference[key]
            assert "choose a new" in run(EARLY+"/mod7/fit.py","--out","own","--seed","11",python=refit_python,refuse=True)
        return dict(sha256=digest(file),members=len(manifest["members"]),tests=tests,short_cache=caches,
                    scoring=scoring,task_metrics=len(metrics["task_metrics"]),rows_per_seed=metrics["rows_per_seed"],
                    refused_overwrites=True,refit=refit)


if __name__=="__main__":
    assert __debug__
    build()
    result=replay(DEST,ROOT/".references/starter-pythia-replay/python312/python.exe")
    write(HERE/"gpt-protocols-replay.json",result)
    print(result["tests"],result["refit"]["train_seconds"])
