"""Train the one frozen CPU job and sample every validation checkpoint without a request limit."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys
import time

from part17_reader_zip import HERE, ROOT, read, write, digest

PLAN = HERE/"lab113-selection-plan.json"


def main(work):
    plan = read(PLAN)
    lab = ROOT/plan["lab"]
    profile = plan["profile"]
    cfg = read(lab/"b-experiment-v1.json")
    assert plan["steps"] == list(range(cfg["save_every"], cfg["total_updates"]+1, cfg["save_every"]))
    assert plan["updates"] == cfg["total_updates"] and profile["device"] == "cpu"
    work.mkdir(parents=True, exist_ok=False)
    start = datetime.now(timezone.utc).isoformat()
    env = {**os.environ, "PYTHONUTF8":"1", "PYTHONDONTWRITEBYTECODE":"1", "CUDA_VISIBLE_DEVICES":"",
           "OMP_NUM_THREADS":"1", "MKL_NUM_THREADS":"1", "TRANSFORMERS_OFFLINE":"1", "HF_HUB_OFFLINE":"1"}
    def invoke(label, args):
        cmd = [sys.executable, "-B", "-X", "utf8", str(lab/"b_unified_experiment_v1.py"), *args, "--device", "cpu", "--output", label]
        begin = time.monotonic()
        with (work/(label+".log")).open("xb") as log:
            subprocess.run(cmd, cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        return {"label":label, "args":cmd[5:], "exit":0, "seconds":round(time.monotonic()-begin,3),
                "log_sha256":digest(work/(label+".log"))}

    trained = invoke("train", ["train", "--sharing",profile["sharing"], "--representation",profile["representation"],
                              "--seed",str(profile["seed"]), "--micro-batch",str(profile["micro_batch"]), "--updates",str(plan["updates"])])
    assert read(work/"train/completion.json")["status"] == "completed_requested_updates"
    def sample(step):
        name = f"val-{step:04d}"
        result = invoke(name, ["sample", "--checkpoint",f"train/step-{step:06d}.pt", "--split","validation",
                               "--sampling-steps",str(plan["validation"]["sample_steps"]), "--condition-mode","full"])
        meta = read(work/name/"sample.json")
        assert meta["requests_selected"] == 672 and meta["complete_request_plan"] and meta["next_step"] == step
        print(name, result["seconds"], flush=True)
        return result
    with ThreadPoolExecutor(max_workers=2) as pool:
        runs = list(pool.map(sample, plan["steps"]))
    write(work/"execution.json", dict(plan_sha256=digest(PLAN), started_utc=start, train=trained, validation=runs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_work_directory", type=Path)
    main(parser.parse_args().new_work_directory.resolve())
