"""Run three bounded, two-process CPU stages on Lab 121's original author fixture."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
PREPARED = HERE/"results/data-stage-v2/prepared"
MANIFEST = "f3b7fe1047af8dae67f0858385d2f6d6922b88e63ed5e7f26f4bacfa1d88765f"
PY = [sys.executable, "-E", "-B", "-X", "utf8"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, data):
    with path.open("x", encoding="utf8", newline="\n") as f:
        print(json.dumps(data, ensure_ascii=False, indent=2), file=f)


def environment():
    env = os.environ.copy()
    for key in ("GLOO_DEVICE_TRANSPORT", "GLOO_SOCKET_IFNAME", "GLOO_SOCKET_FAMILY",
                "PYTHONPATH", "PYTHONHOME"):
        env.pop(key, None)
    env.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
               CUDA_VISIBLE_DEVICES="")
    return env


def stage(root, name, extra):
    print(f"{name} ...", flush=True)
    workers = []
    with TemporaryDirectory() as td, ExitStack() as files:
        store = (Path(td)/"store").as_uri()
        try:
            for rank in range(2):
                cmd = PY + [HERE/"train_distributed_v1.py", "--profile", "cpu_ddp_check",
                            "--purpose", "engineering", "--condition", "retain", "--seed", "17",
                            "--prepared", PREPARED, "--expected-manifest-sha256", MANIFEST,
                            "--output", root/name, "--rank", str(rank), "--local-rank", str(rank),
                            "--world-size", "2", "--init-method", store, *extra]
                logs = [files.enter_context((root/f"{name}-{rank}.{s}").open("xb"))
                        for s in ("stdout", "stderr")]
                workers.append(subprocess.Popen(cmd, stdout=logs[0], stderr=logs[1], env=environment()))
            deadline = time.monotonic() + 300
            while any(w.poll() is None for w in workers):
                if time.monotonic() >= deadline:
                    raise TimeoutError(name)
                time.sleep(0.2)
        finally:
            for w in workers:
                if w.poll() is None:
                    w.kill()
                w.wait()
            codes = [w.returncode for w in workers]
            write(root/(name+"-exit.json"), codes)
    if codes != [0, 0]:
        raise RuntimeError(f"{name} exits {codes}. Check both .stderr files in {root}")
    return json.loads((root/name/"run.json").read_bytes())


def run(root):
    if digest(PREPARED/"manifest.json") != MANIFEST:
        raise ValueError("expected the unmodified author fixture from Lab 121 V3")
    root.mkdir(parents=True, exist_ok=False)
    stage(root, "continuous", [])
    prefix = stage(root, "prefix", ["--stop-after", "2"])
    ckpt = root/"prefix/checkpoint-000002.pt"
    entry = prefix["checkpoints"][-1]
    if entry["file"] != ckpt.name or entry["completed_updates"] != 2 or digest(ckpt) != entry["sha256"]:
        raise ValueError("prefix checkpoint identity mismatch")
    stage(root, "resumed", ["--resume", ckpt, "--resume-sha256", entry["sha256"]])
    subprocess.run(PY + [HERE/"audit_distributed_v1.py", "--root", root, "--prepared", PREPARED,
                         "--output", root/"audit.json"], check=True, env=environment(), timeout=180)
    compare(root)


def compare(root):
    """Compare the two paths at both boundaries, reading only checkpoints created here."""
    os.environ.update(environment())
    import torch
    from audit_cpu_v1 import equal
    from train_distributed_v1 import tensor_digest

    def read(name, step):
        run = json.loads((root/name/"run.json").read_bytes())
        ckpt = root/name/f"checkpoint-{step:06d}.pt"
        entry = json.loads(ckpt.with_suffix(".json").read_bytes())
        if (entry not in run["checkpoints"] or entry["file"] != ckpt.name or entry["sha256"] != digest(ckpt)
                or entry["bytes"] != ckpt.stat().st_size or entry["completed_updates"] != step):
            raise ValueError("checkpoint record mismatch")
        state = torch.load(ckpt, map_location="cpu", weights_only=True)
        identity = state["identity"]
        if (identity != run["identity"] or identity["prepared_manifest_sha256"] != MANIFEST
                or identity["world_size"] != 2 or identity["backend"] != "gloo"
                or identity["purpose"] != "engineering" or identity["device_type"] != "cpu"
                or identity["seed"] != 17 or identity["condition"] != "retain"
                or state["completed_updates"] != step or state["target_presentations"] != step*64
                or state["history"] != run["history"][:step] or state["validation"] != run["validation"][:step//2]
                or [r["rank"] for r in state["ranks"]] != [0, 1]):
            raise ValueError("unexpected training state")
        for source, expected in identity["sources"].items():
            if digest(HERE/source) != expected or digest(root/name/"source"/source) != expected:
                raise ValueError("source mismatch")
        for part in ("model", "optimizer"):
            if any(rank[part+"_digest"] != tensor_digest(state[part]) for rank in state["ranks"]):
                raise ValueError("rank digest mismatch")
        return state, entry["sha256"]

    rows = []
    for step, other in [(2, "prefix"), (4, "resumed")]:
        left, a = read("continuous", step)
        right, b = read(other, step)
        checks = {key: equal(left[key], right[key]) for key in left}
        if left.keys() != right.keys() or not all(checks.values()):
            raise ValueError(f"state differs at {step}: {checks}")
        rows.append(dict(step=step, other=other, continuous_sha256=a, other_sha256=b, equal=checks))
    write(root/"boundaries.json", rows)
    print("Both boundaries matched. Read audit.json and boundaries.json.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="new output directory")
    args = parser.parse_args()
    run(args.output.resolve())
