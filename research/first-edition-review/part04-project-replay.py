"""Exercise the delivered ZIP in independent CPU processes and compare both complete histories."""
from hashlib import sha256
from importlib import import_module
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy
import torch

from part17_reader_zip import HERE, ROOT, digest, write

archive = import_module("part04-reader-pack")


def run(folder, script, *args, error=None):
    cmd = [sys.executable,"-B","-X","utf8",script,*args]
    proc = subprocess.run(cmd,cwd=folder,capture_output=True,encoding="utf8",timeout=150,
                          env=dict(os.environ,PYTHONIOENCODING="utf-8",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1"))
    if error:
        assert proc.returncode != 0 and error in proc.stderr,(cmd,proc.stderr)
        return
    assert proc.returncode == 0,(cmd,proc.stderr[-1200:])
    return proc.stdout,proc.stderr


def equal_state(a,b):
    if isinstance(a,torch.Tensor):
        return isinstance(b,torch.Tensor) and a.dtype==b.dtype and torch.equal(a,b)
    if isinstance(a,dict):
        return a.keys()==b.keys() and all(equal_state(a[k],b[k]) for k in a)
    if isinstance(a,list):
        return len(a)==len(b) and all(equal_state(x,y) for x,y in zip(a,b))
    return a==b


def inspect_predictions(weights, result, rows):
    # Recompute the two affines, ReLU and cross-entropy without calling the model.
    m = {k:v.tolist() for k,v in weights["model"].items()}
    def affine(x, layer):
        return [sum(a*b for a,b in zip(x,w))+bias for w,bias in zip(m[layer+".weight"],m[layer+".bias"])]
    groups=weights["representation"]["keywords"]
    for item, (sample_id,text,label) in zip(result["samples"],rows,strict=True):
        x=[sum(word in text.lower() for word in group) for group in groups]
        hidden=[max(0.,v) for v in affine([v/s for v,s in zip(x,m["feature_scale"])],"hidden")]
        scores=affine(hidden,"output")
        top=max(scores)
        nll=math.log(sum(math.exp(v-top) for v in scores))+top-scores[label]
        assert (item["id"],item["label"],item["features"],item["prediction"])==(sample_id,label,x,scores.index(top))
        assert math.isclose(item["loss"],nll,rel_tol=1e-12,abs_tol=1e-12)


def check():
    assert torch.__version__=="2.8.0+cpu" and numpy.__version__=="2.5.3"
    files=archive.pack(False)
    test_name="labs/17-training-diagnostics/topic-test.json"
    with TemporaryDirectory(prefix="fourth-book-") as tmp, ZipFile(archive.ZIP) as z:
        folder=Path(tmp)/"第四编 项目"
        for name in files:
            if name==test_name:
                continue
            path=folder/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(z.read(name))
        lab=folder/"labs/17-training-diagnostics"
        checks={}
        for slug in archive.NAMES:
            stdout,stderr=run(folder/"labs"/slug,"check_examples.py")
            match=re.search(r"Ran (\d+) tests?|(\d+) focused checks passed",stderr+"\n"+stdout)
            assert match,(slug,stderr,stdout)
            checks[slug]=int(match[1] or match[2])
        assert list(checks.values())==[23,27,27,19,19]
        for args in (("--out","full"),("--out","cut","--until","17"),
                     ("--resume","cut/latest.pt","--out","joined")):
            run(lab,"train_topics.py",*args)
        run(lab,"train_topics.py","--resume","cut/best.pt","--out","wrong",error="requires latest.pt")
        run(lab,"train_topics.py","--resume","cut/latest.pt","--out","wrong","--until","17",error="after step")
        run(lab,"train_topics.py","--out","joined",error="new output directory")
        assert not (lab/"wrong").exists()
        def read_state(name):
            return torch.load(lab/name,map_location="cpu",weights_only=True)
        full=read_state("full/latest.pt")
        cut=read_state("cut/latest.pt")
        joined=read_state("joined/latest.pt")
        assert equal_state(full,joined) and equal_state(full["best"],read_state("joined/best.pt"))
        assert (lab/"full/history.json").read_bytes()==(lab/"joined/history.json").read_bytes()
        assert cut["history"]==full["history"][:17]
        widget=json.loads((ROOT/"docs/.vitepress/theme/data/topic-checkpoints.json").read_bytes())
        assert widget==[dict(step=r["step"],ids=r["ids"],hits=r["valid_hits"],loss=r["valid_loss"]) for r in full["history"]]
        best=full["best"]
        assert best["step"]==cut["best"]["step"]==11 and full["step"]==48
        assert not equal_state(best["model"],full["model"])
        history=full["history"]
        assert max(history,key=lambda r:r["valid_hits"])["step"]==best["step"]
        for start in range(0,len(history),3):
            assert sorted(s for r in history[start:start+3] for s in r["ids"])==[f"t{i}" for i in range(1,10)]
        # Now give the evaluator its held-out data, and remove access to the training snapshots and validation file.
        (folder/test_name).write_bytes(z.read(test_name))
        independent=folder/"独立评测"
        independent.mkdir()
        for name in ("evaluate_topics.py","topic_project.py","training_diagnostics.py","topic-test.json","joined/best.pt"):
            (independent/Path(name).name).write_bytes((lab/name).read_bytes())
        evaluated=json.loads(run(independent,"evaluate_topics.py","best.pt")[0])
        test_rows=json.loads((independent/"topic-test.json").read_bytes())
        inspect_predictions(best,evaluated["test"],test_rows)
        assert evaluated["test"]["correct"]==5 and evaluated["majority_correct"]==2
        s2,s4=evaluated["test"]["samples"][1::2][:2]
        assert s2["features"]==s4["features"]==[1,1,0] and s2["label"]!=s4["label"]
        assert s2["prediction"]==s4["prediction"]
        run(lab,"evaluate_topics.py","joined/latest.pt",error="expected matching selected weights")
        valid_path=lab/"topic-validation.json"
        rows=json.loads(valid_path.read_bytes())
        rows[0][2]=2
        valid_path.write_bytes(json.dumps(rows,ensure_ascii=False).encode())
        run(lab,"train_topics.py","--resume","cut/latest.pt","--out","wrong",error="same data")
        assert not (lab/"wrong").exists()
        norm=json.loads(run(lab,"norm_groups.py")[0])
        a,b=norm
        assert a["features"][0]==b["features"][0]==[2,0,0]
        assert a["ln"][0]==b["ln"][0] and a["residual"][0]==b["residual"][0]
        assert math.isclose(a["bn"][0][0], .5/math.sqrt(.25+1e-5)) and b["bn"][0][0]==0
        ref=(2-2/3)/math.sqrt(8/9+1e-5)
        assert math.isclose(a["ln"][0][0],ref) and len(a["hidden"][0])==2
        prior=json.loads((HERE/"part04-precision.json").read_bytes())["runs"]
        precision=[json.loads(run(lab,"precision_bill.py",*flags)[0]) for flags in ([],["--bf16"])]
        assert precision==prior
        return dict(archive_sha256=digest(archive.ZIP),bytes=archive.ZIP.stat().st_size,checks=checks,
                    members={k:sha256(v).hexdigest() for k,v in files.items()},
                    python=sys.version.split()[0],torch=str(torch.__version__),numpy=numpy.__version__,
                    contract=full["contract"],history=history,widget_rows_verified=len(widget),cut=17,
                    equal_model_optimizer_best_and_history=True,
                    tested_rejections=["best as resume","same step","existing output","latest as selected","changed validation"],
                    held_out_absent_during_training=True,evaluation=evaluated,norm=norm,precision=precision)


if __name__=="__main__":
    report=check()
    write(HERE/"part04-project-replay.json",report)
    print(report["checks"],report["evaluation"]["selected_step"],report["evaluation"]["test"]["correct"])
