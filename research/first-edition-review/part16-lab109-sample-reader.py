"""Download-package replay: verify 24 first-condition batches and resume one full registered job."""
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


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def replay(archive):
    manifest=read(HERE/"part16-lab109-sample-bundle.json")
    assert sha(archive)==manifest["sha256"]
    jobs=slots=previews=probes=0
    with TemporaryDirectory(prefix="llm0-ddim-reader-") as tmp:
        root=Path(tmp)
        with ZipFile(archive) as z:
            prefix="conditional-ddim/"
            assert sorted(z.namelist())==sorted(prefix+n for n in manifest["members"])
            for name,h in manifest["members"].items():
                p=(root/name).resolve()
                assert p.is_relative_to(root)
                data=z.read(prefix+name)
                assert hashlib.sha256(data).hexdigest()==h
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(data)
        lab=Path("labs/109-latent-image-generation")
        review=Path("research/first-edition-review")
        rec=review/"part16-conditional-diffusion"
        first=review/"part16-first-stage"
        lesson=read(root/"docs/public/labs/conditional-ddim/lesson.json")
        pairs=read(root/rec/"sample-summary.json")
        subprocess.run([sys.executable,"-B","-X","utf8",str(review/"part16-lab109-sample-overview.py")],cwd=root,check=True)
        assert read(root/rec/"sample-summary.json")==pairs
        subprocess.run([sys.executable,"-B","-X","utf8",str(lab/"b_sample_controls.py"),"--diffusion",str(rec),
                        "--first-stage",str(first),"--out","controls.json"],cwd=root,check=True)
        assert read(root/"controls.json")==read(root/rec/"sample-controls.json")
        def sample(name,out,*opts,ok=True):
            proc=subprocess.run([sys.executable,"-B","-X","utf8",str(lab/"b_conditional_sample.py"),"--job",name,
                "--diffusion",str(rec),"--first-stage",str(first),"--out",str(out),*map(str,opts)],
                cwd=root,capture_output=True)
            if ok and proc.returncode:
                raise RuntimeError(proc.stderr.decode("utf8","replace")[-2200:])
            return proc
        for route,grid in lesson["routes"].items():
            for cfg in grid.values():
                name=cfg["job"]
                old=root/rec/"samples"/name
                proof=read(old/"report.json")
                with np.load(root/rec/"sample-galleries"/(name+".npz")) as gallery:
                    values=gallery["first_four"]
                    assert values.shape==(24,4,3,32,32)
                    for i,cond in enumerate(lesson["conditions"]):
                        cid=cond["id"]
                        px=np.rint((values[i].astype(np.float64)/2+.5)*255).astype(np.uint8)
                        h=hashlib.sha256(px.transpose(2,0,3,1).reshape(32,128,3).tobytes()).hexdigest()
                        c=cfg["cells"][cid]
                        assert h==c["strip_sha256"]
                        rows=[json.loads(line) for line in (old/cid/"slots.jsonl").read_bytes().splitlines()]
                        assert len(rows)==128 and c["accepted"]==sum(r["accepted"] for r in rows)
                        assert c["matched"]==sum(r["matched"] for r in rows)
                        slots+=len(rows)
                        previews+=4
                out=Path("prefixes")/name
                sample(name,out,"--stop-after-conditions","1")
                current=root/out
                limited=read(current/"report.json")
                assert limited["status"]=="interrupted" and limited["completed"]==128 and limited["planned"]==3072
                assert limited["unfinished_slots"]==list(range(128,3072)) and not limited["passed_all_conditions"]
                cid=lesson["conditions"][0]["id"]
                assert read(current/cid/"receipt.json")==read(old/cid/"receipt.json")
                assert read(current/cid/"receipt.json")["files"]["trajectory.npz"]==sha(old/cid/"trajectory.npz")
                jobs+=1;probes+=128
            print("verified first batches",route,flush=True)
        name="S-VQ-101-n16-s1-r11"
        previous=Path("prefixes")/name
        dest=Path("my-samples")/name
        sample(name,dest,"--resume-from",previous)
        actual=read(root/dest/"report.json")
        original=read(root/rec/"samples"/name/"report.json")
        for key in ("shards","condition_results","completed","accepted","matched","completed_forward_calls","completed_decoder_examples"):
            assert actual[key]==original[key],key
        unchanged=sha(root/dest/"report.json")
        proc=sample(name,dest)
        assert b"verified existing complete job" in proc.stdout and sha(root/dest/"report.json")==unchanged
        subprocess.run([sys.executable,"-B","-X","utf8",str(review/"part16-lab109-sample-check.py"),"--job",name,
                        "--diffusion",str(rec),"--first-stage",str(first),"--samples",str(dest.parent),"--out","rechecked.json"],cwd=root,check=True)
        assert read(root/"rechecked.json")["slots"]==3072
        altered=root/"altered"
        altered.mkdir()
        changed=read(root/previous/"plan.json")
        changed["sampling_environment"]["torch"]="different"
        (altered/"plan.json").write_text(json.dumps(changed),encoding="utf8")
        old_report=read(root/previous/"report.json")
        old_report["plan_sha256"]=sha(altered/"plan.json")
        (altered/"report.json").write_text(json.dumps(old_report),encoding="utf8")
        rejected=sample(name,"unexpected","--resume-from",altered,ok=False)
        assert rejected.returncode and b"Previous samples used a different" in rejected.stderr and not (root/"unexpected").exists()
    return dict(archive_sha256=manifest["sha256"],members=len(manifest["members"]),jobs=jobs,scored_rows_checked=slots,
                float_preview_images_checked=previews,fresh_first_condition_slots=probes,
                additional_generated_after_resume=3072-128,total_new_images=probes+3072-128,
                full_vq_job_rechecked=True,existing_job_verified_without_regeneration=True,changed_environment_rejected=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("archive","out"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    result=replay(a.archive)
    a.out.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result)
