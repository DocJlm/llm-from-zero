"""Replay the reader instructions from a verified Lab108 ZIP in a fresh directory."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import torch


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(archive, task):
    here = Path(__file__).resolve().parent
    name = {"B1": "denoising-points", "B2": "denoising-stripes"}[task]
    manifest = json.loads((here / f"part16-{name}-bundle.json").read_bytes())
    assert digest(archive) == manifest["sha256"]
    with TemporaryDirectory(prefix="llm0-reader-") as temp:
        root = Path(temp) / name
        with ZipFile(archive) as z:
            assert sorted(z.namelist()) == sorted(f"{name}/{p}" for p in manifest["members"])
            for member, sha in manifest["members"].items():
                target = (root / member).resolve()
                assert target.is_relative_to(root)
                data = z.read(f"{name}/{member}")
                assert hashlib.sha256(data).hexdigest() == sha
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        lab = Path("labs/108-image-diffusion")
        review = Path("research/first-edition-review")
        record = root / review / "part16-denoising-record"
        job = f"B01-{task}-101"
        calls = []

        def run(script, *args):
            command = [str(script), *args]
            subprocess.run([sys.executable, "-B", "-X", "utf8", *command], cwd=root, check=True)
            calls.append(command)

        run(review / "part16-denoising-check.py", "--task", task)
        run(lab / "b_resume_probe.py", "--task", task, "--out", "my-checks")
        run(lab / "b_train.py", "--job", job, "--checks", "my-checks", "--out", f"my-train/{job}")
        run(lab / "b_measure.py", "--task", task, "--seed", "101", "--groups", "B02", "B03", "B05",
            "--train", "my-train", "--out", "my-outcomes")
        original = record / "train" / job
        copy = root / "my-train" / job
        assert digest(copy / "trace.jsonl") == digest(original / "trace.jsonl")
        sys.path.insert(0, str(root / lab))
        from b_resume_probe import same_tree
        checkpoints = sorted(p.name for p in original.glob("*.pt"))
        assert checkpoints == sorted(p.name for p in copy.glob("*.pt"))
        for file in checkpoints:
            states = [torch.load(folder / file, weights_only=True, map_location="cpu") for folder in [copy, original]]
            assert same_tree(*states), file
        groups = {}
        slots = 0
        for actual in sorted((root / "my-outcomes").iterdir()):
            reference = record / "outcomes" / actual.name
            files = sorted(actual.glob("*.npz"))
            assert len(files) == 1
            with np.load(files[0], allow_pickle=False) as a, np.load(reference / files[0].name, allow_pickle=False) as b:
                assert sorted(a.files) == sorted(b.files)
                for key in a.files:
                    assert a[key].dtype == b[key].dtype and np.array_equal(a[key], b[key], equal_nan=True), (actual.name, key)
                if "x0" in a.files:
                    slots += len(a["x0"])
                    assert digest(actual / "first-64.png") == digest(reference / "first-64.png")
                groups[actual.name] = a.files
        assert len(groups) == 8
        return dict(task=task, archive_sha256=manifest["sha256"], members=len(manifest["members"]), commands=calls,
                    seed=101, updates=len((copy/"trace.jsonl").read_bytes().splitlines()),
                    trace_sha256=digest(copy/"trace.jsonl"), identical_checkpoint_states=checkpoints,
                    identical_arrays=groups, reproduced_sample_slots=slots)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--task", required=True, choices=("B1", "B2"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = replay(args.archive, args.task)
    args.out.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(result["updates"], result["reproduced_sample_slots"])
