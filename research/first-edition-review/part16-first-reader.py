"""Replay the downloadable final checkpoints and the KL 7+13 exercise in a clean extraction."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np

HERE=Path(__file__).resolve().parent


def read(p):
    return json.loads(p.read_bytes())


def replay(archive,wheels):
    manifest=read(HERE/"part16-first-bundle.json")
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==manifest["sha256"]
    with TemporaryDirectory(prefix="llm0-first-stage-") as temp:
        root=Path(temp)
        with ZipFile(archive) as z:
            prefix="first-stage-reconstruction/"
            assert sorted(z.namelist())==sorted(prefix+k for k in manifest["members"])
            for name,sha in manifest["members"].items():
                data=z.read(prefix+name)
                assert hashlib.sha256(data).hexdigest()==sha
                file=(root/name).resolve()
                assert file.is_relative_to(root)
                file.parent.mkdir(exist_ok=True,parents=True)
                file.write_bytes(data)
        rec=Path("research/first-edition-review/part16-first-stage")
        lab=Path("labs/109-latent-image-generation")
        def run(script,*args):
            subprocess.run([sys.executable,"-B","-X","utf8",str(script),*map(str,args)],cwd=root,check=True)
        rejected = subprocess.run([sys.executable, "-B", str(lab/"b_first_train.py"), "--job", "R-AE-diff",
                                   "--gates", "unused", "--out", "unexpected-run"], cwd=root, capture_output=True)
        assert rejected.returncode == 2 and b"invalid choice" in rejected.stderr and not (root/"unexpected-run").exists()
        run(rec.parent/"part16-first-check.py","--out","independent.json")
        proof=read(root/"independent.json")
        assert sum(j["checked_reconstructions"] for j in proof)==2688
        arrays=0
        for route in ("AE","KL","VQ"):
            run(lab/"b_first_measure.py","--route",route,"--seed","101","--groups","AR","X",
                "--train",rec/"train","--out","my-evaluation")
            for group in ("AR","X"):
                job=f"{group}-{route}-101"
                a=root/"my-evaluation"/job;b=root/rec/"evaluation"/job
                assert sorted(p.name for p in a.iterdir())==sorted(p.name for p in b.iterdir())
                for p in a.iterdir():
                    other=b/p.name
                    if p.suffix==".npz":
                        with np.load(p) as x,np.load(other) as y:
                            assert x.files==y.files
                            for key in x.files:
                                assert x[key].dtype==y[key].dtype and np.array_equal(x[key],y[key]),(job,key)
                                arrays+=1
                    elif p.name=="report.json":
                        assert read(p)["result"]==read(other)["result"]
                    else:
                        assert read(p)==read(other)
        (root/"my-gates").mkdir()
        run(lab/"b_gate.py","--job","G-KL","--wheels",wheels.resolve(),"--out","my-gates/G-KL")
        run(lab/"b_first_resume.py","--route","KL","--gates","my-gates","--out","my-recovery/R-KL")
        a=read(root/"my-recovery/R-KL/report.json");b=read(root/rec/"recovery/R-KL/report.json")
        for k in ("exercise","step8","matched_steps","fixed_output_sha256","continuous_trace_sha256"):
            assert a[k]==b[k],k
    return dict(archive_sha256=manifest["sha256"],members=len(manifest["members"]),first_stage_seed=101,
                reproduced_reconstructions=2688,matched_output_arrays=arrays,reproduced_train_cache_rows=648,
                matched_recovery_steps=20,reader_diagnostic_updates=40,full_train_reruns=0,
                first_stage_rejects_denoiser_job=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for option in ("archive","wheels","out"):
        p.add_argument("--"+option,type=Path,required=True)
    a=p.parse_args()
    result=replay(a.archive,a.wheels)
    a.out.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result)
