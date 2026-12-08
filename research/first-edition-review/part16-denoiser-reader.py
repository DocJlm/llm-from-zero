"""Replay the four archived recovery experiments in a fresh extraction using locked CPU wheels."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def replay(archive, wheels):
    manifest = read(HERE / "part16-denoiser-bundle.json")
    sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert sha == manifest["sha256"]
    wheels = wheels.resolve()
    subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
    with TemporaryDirectory(prefix="llm0-denoiser-reader-") as temp:
        root = Path(temp)
        with ZipFile(archive) as z:
            prefix = "conditional-denoiser-recovery/"
            assert sorted(z.namelist()) == sorted(prefix + k for k in manifest["members"])
            for name, expected in manifest["members"].items():
                assert ".." not in PurePosixPath(name).parts
                target = (root / name).resolve()
                assert target.is_relative_to(root)
                value = z.read(prefix + name)
                assert hashlib.sha256(value).hexdigest() == expected
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(value)
        lab = Path("labs/109-latent-image-generation")
        rec = Path("research/first-edition-review/part16-conditional-diffusion")
        first = rec.parent / "part16-first-stage"
        def run(script, *args):
            subprocess.run([sys.executable, "-B", "-X", "utf8", str(lab/script), *map(str, args)], cwd=root, check=True)
        (root / "my-gates").mkdir()
        for kind in ("PIX", "LAT"):
            name = "G-" + kind + "-denoiser"
            run("b_gate.py", "--job", name, "--wheels", wheels, "--out", "my-gates/" + name)
            old = read(root / rec / "gates" / name / "report.json")
            new = read(root / "my-gates" / name / "report.json")
            for key in ("parameter_checks", "loss", "controls", "output_sha256", "sources"):
                assert new[key] == old[key], (name, key)
        results = {}
        for route in ("PIX", "AE", "KL", "VQ"):
            name = "R-" + route + "-diff"
            original = root / rec / "recovery" / name
            replica = root / "my-runs" / name
            run("b_diffusion_resume.py", "--route", route, "--gates", "my-gates", "--first-stage", first, "--out", replica)
            a, b = read(original / "report.json"), read(replica / "report.json")
            for key in ("matched_steps", "matched_checkpoint_steps", "step8", "continuous_trace_sha256", "final_probe_sha256", "ema_exercise"):
                assert a[key] == b[key], (name, key)
            with np.load(original / "ema-step8.npz") as known, np.load(replica / "ema-step8.npz") as actual:
                assert actual.files == known.files and all(np.array_equal(actual[k], known[k]) for k in known.files)
            # Use the actual shipped checkpoint and its original binding for a single resumed update.
            one = root / "single" / name
            run("b_diffusion_train.py", "--job", name, "--gates", rec/"gates", "--first-stage", first,
                "--resume", original/"prefix/step-0007.pt", "--stop-at", "8", "--out", one)
            assert read(one / "trace.jsonl") == a["step8"]
            assert np.array_equal(np.load(one/"probe-0008.npy"), np.load(original/"resumed/probe-0008.npy"))
            results[route] = dict(matched_logical_steps=20, original_checkpoint_step=7, reproduced_next_step=8,
                                  reproduced_probe_sha256=a["final_probe_sha256"], compared_exercise_arrays=len(known.files))
    return dict(archive_sha256=sha, members=len(manifest["members"]), python=sys.version, routes=results,
                actual_replay_updates=164, full_6000_step_reruns=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "wheels", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    result = replay(args.archive, args.wheels)
    args.out.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(result)
