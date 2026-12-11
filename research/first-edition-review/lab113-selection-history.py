"""Recheck twelve frozen validation schedules and compare the independently repeated CPU job."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import torch
from part17_reader_zip import ROOT, HERE, read, write, digest

HISTORY = HERE/"part16-lab113"
LAB = ROOT/"labs/113-unified-multimodal"


def lines(path):
    return [json.loads(s) for s in path.read_bytes().splitlines()]


def same_state(left, right):
    if isinstance(left, torch.Tensor):
        return isinstance(right,torch.Tensor) and left.dtype == right.dtype and torch.equal(left,right)
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(same_state(left[k], right[k]) for k in left)
    if isinstance(left, (list,tuple)):
        return type(left) is type(right) and len(left)==len(right) and all(same_state(a,b) for a,b in zip(left,right))
    return type(left) is type(right) and left == right


def verify(work):
    plan = read(HERE/"lab113-selection-plan.json")
    frozen = read(HISTORY/"selection.json")
    assert digest(LAB/"b_select_complete_v1.py") == frozen["selector_sha256"]
    assert digest(LAB/"B_SELECTION_ADDENDUM_V1.md") == frozen["addendum_sha256"]
    env = {**os.environ, "PYTHONUTF8":"1", "PYTHONDONTWRITEBYTECODE":"1", "CUDA_VISIBLE_DEVICES":"",
           "OMP_NUM_THREADS":"1", "MKL_NUM_THREADS":"1"}
    with TemporaryDirectory(prefix="twelve-schedules-") as tmp:
        def compare_job(pair):
            job, old = pair
            target = Path(tmp)/job
            paths = [HISTORY/"validation"/job/str(s) for s in plan["steps"]]
            subprocess.run([sys.executable,"-B","-X","utf8",LAB/"b_select_complete_v2.py","--runs",*paths,"--output",target],
                           check=True,capture_output=True,timeout=180,cwd=ROOT,env=env)
            new = read(target/"selection.json")
            assert new["validation_checkpoints"] == plan["steps"] and new["profile"] == old["profile"]
            for c, ref, folder in zip(new["all_candidates"],old["candidates"],paths,strict=True):
                assert all(c[key] == ref[key] for key in ("step","key","checkpoint_sha256"))
                assert digest(folder/"sample.json") == ref["sample_sha256"]
            chosen = new["chosen"]
            assert chosen["step"] == old["chosen"]["step"] and chosen["checkpoint_sha256"] == old["chosen"]["checkpoint_sha256"]
            return dict(job=job, steps=new["validation_checkpoints"], chosen=chosen["step"], checkpoint_sha256=chosen["checkpoint_sha256"])
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = list(pool.map(compare_job, frozen["jobs"].items()))
    profile = "shared-full-seed11"
    prior = HISTORY/"training"/profile
    def without_time(row):
        return {k:v for k,v in row.items() if k!="elapsed_seconds_this_update"}
    logs = lines(work/"train/updates.jsonl")
    assert len(logs) == 2000 and [without_time(v) for v in logs] == [without_time(v) for v in lines(prior/"updates.jsonl")]
    comparisons = []
    tensor_count = 0
    for step in plan["steps"]:
        file = f"step-{step:06d}.pt"
        states = [torch.load(p/file, map_location="cpu", weights_only=True) for p in (work/"train",prior)]
        assert same_state(*states), step
        current = work/f"val-{step:04d}"
        stored = HISTORY/"validation"/profile/str(step)
        assert read(current/"metrics.json") == read(stored/"metrics.json")
        old_raw = (stored/"raw.f32le").read_bytes()
        count = 0
        for a,b in zip(lines(current/"predictions.jsonl"),lines(stored/"predictions.jsonl"),strict=True):
            fields = {"raw_file","raw_offset_bytes","raw_sha256"}
            assert {k:v for k,v in a.items() if k not in fields} == {k:v for k,v in b.items() if k not in fields}
            if "raw_file" in a:
                t = torch.load(current/a["raw_file"], map_location="cpu", weights_only=True)
                assert t["request_id"] == a["request_id"] and tuple(t["raw_RGB"].shape) == (16,16,3)
                raw = t["raw_RGB"].numpy().astype("<f4",copy=False).tobytes()
                at = b["raw_offset_bytes"]
                assert sha256(raw).hexdigest()==b["raw_sha256"] and old_raw[at:at+len(raw)]==raw
                count += 1
        assert count==288
        tensor_count += count
        comparisons.append(dict(step=step, prediction_rows=672, equal_raw_arrays=count, equal_checkpoint_state=True))
    return dict(previous_selection_sha256=digest(HISTORY/"selection.json"), jobs=jobs,
                historical_candidates=sum(len(j["steps"]) for j in jobs), repeated_job=profile,
                equal_training_log_rows_excluding_elapsed=len(logs), repeated_checkpoints=comparisons,
                equal_raw_arrays=tensor_count)


if __name__ == "__main__":
    report = verify(Path(sys.argv[1]).resolve(strict=True))
    write(HERE/"selection-steps-history.json",report)
    print(report["historical_candidates"],report["equal_raw_arrays"],len(report["jobs"]))
