"""Compare continuous and restarted Lab109 denoising, including the shadow weights at update eight."""
import argparse
from pathlib import Path
import subprocess
import sys

import numpy as np
import torch

from b_diffusion_train import DiffusionRun
from b_first_resume import checkpoint, same, trace
from b_first_train import LAB, digest, job_table, read, save_json, setup, tensor_sha


def verify(job, folder, gates, first_stage):
    continuous, prefix, resumed = (folder / name for name in ("continuous", "prefix", "resumed"))
    full = trace(continuous)
    left, right = trace(prefix), trace(resumed)
    if [s["step"] for s in full] != list(range(1, 21)) or len(left) != 7 or len(right) != 13 or full != left + right:
        raise ValueError("Recovery diverged during the registered updates")
    assert read(resumed / "report.json")["parent_checkpoint_sha256"] == digest(prefix / "step-0007.pt")
    for step, other in ((0, prefix), (7, prefix), (8, resumed), (20, resumed)):
        assert same(checkpoint(continuous, step), checkpoint(other, step)), step
        name = f"probe-{step:04d}.npy"
        assert np.array_equal(np.load(continuous / name), np.load(other / name)), name

    # A second calculation starts with saved states on opposite sides of the update.
    setup(job["seed"])
    before, after = checkpoint(prefix, 7), checkpoint(resumed, 8)
    spec = read(LAB / "b-design-v1.json")["denoiser"]
    decay = spec["ema_decay"]
    wrong = {}
    for name, raw8 in after["raw"].items():
        correct = torch.add(before["ema"][name] * decay, raw8, alpha=1 - decay)
        assert torch.equal(correct, after["ema"][name]), name
        wrong[name] = torch.add(before["raw"][name] * decay, raw8, alpha=1 - decay)
    run = DiffusionRun(job, gates, first_stage)
    run.restore(resumed / "step-0008.pt")
    baseline = run.probe()
    run.ema.load_state_dict(wrong)
    reset = run.probe()
    assert np.array_equal(baseline, np.load(resumed / "probe-0008.npy"))
    assert np.array_equal(baseline[0], reset[0]) and not np.array_equal(baseline[1], reset[1])
    delta = np.abs(baseline[1].astype(np.float64) - reset[1])
    np.savez_compressed(folder / "ema-step8.npz", raw=baseline[0], ema=baseline[1], reset_ema=reset[1],
                        x=run.probe_x.numpy(), time=run.probe_k.numpy(), attributes=run.probe_attrs.numpy(),
                        drop=run.probe_drop.numpy())

    # Independently replay all five streams to check the row numbers, time, null mask and noise assignment.
    from hashlib import sha256
    streams = {}
    for name in before["streams"]:
        key = f"Lab109/v1|stream|{job['route']}-diff|{job['seed']}|{name}".encode()
        streams[name] = torch.Generator().manual_seed(int.from_bytes(sha256(key).digest()[:8], "big") % (2**63))
    for row in full:
        batch = spec["batch"]
        idx = torch.randint(len(run.attrs), (batch,), generator=streams["indices"])
        k = torch.randint(len(run.abar), (batch,), generator=streams["time"])
        shape = (batch, *run.source.shape[1:])
        noise = torch.randn(shape, generator=streams["noise"])
        drop = torch.rand(batch, generator=streams["drop"]) < spec["drop_probability"]
        assert [tensor_sha(v) for v in (idx, k, noise, drop)] == [row[n] for n in ("indices", "time", "noise", "drop")]
        clean = run.source[idx]
        if job["route"] == "KL":
            xi = torch.randn(shape, generator=streams["posterior"])
            assert tensor_sha(xi) == row["posterior"]
            clean = clean + torch.exp(.5 * run.logvar[idx]) * xi
        else:
            assert row["posterior"] is None
        clean = clean * run.scale
        alpha = run.abar[k].float().view(batch, 1, 1, 1)
        assert tensor_sha(clean) == row["clean"]
        assert tensor_sha(torch.sqrt(alpha) * clean + torch.sqrt(1 - alpha) * noise) == row["noisy"]
        assert {n: tensor_sha(g.get_state()) for n, g in streams.items()} == row["streams"]
    report = dict(job=job["id"], seed=job["seed"], passed=True, binding=before["binding"], matched_steps=20,
                  actual_optimizer_updates=len(full) + len(left) + len(right), resumed_from=7,
                  matched_checkpoint_steps=[0, 7, 8, 20], matched_fields=list(full[0]), step8=full[7],
                  continuous_trace_sha256=digest(continuous / "trace.jsonl"), final_probe_sha256=digest(resumed / "probe-0020.npy"),
                  ema_exercise=dict(checked_parameter_tensors=len(wrong), unchanged_raw_probe=True,
                                    changed_ema_probe_coordinates=int(np.count_nonzero(delta)),
                                    coordinates=delta.size, maximum_absolute_change=float(delta.max()),
                                    mean_absolute_change=float(delta.mean()), additional_optimizer_updates=0,
                                    arrays_sha256=digest(folder / "ema-step8.npz")))
    save_json(folder / "report.json", report)
    print(job["id"], report["matched_steps"], report["ema_exercise"]["maximum_absolute_change"], flush=True)


def compare(args):
    job = job_table()["R-" + args.route + "-diff"]
    args.out.mkdir(parents=True, exist_ok=False)
    command = [sys.executable, "-B", "-X", "utf8", str(LAB / "b_diffusion_train.py"),
               "--job", job["id"], "--gates", str(args.gates)]
    if args.first_stage is not None:
        command += ["--first-stage", str(args.first_stage)]
    for name, options in (("continuous", []), ("prefix", ["--stop-at", "7"]),
                          ("resumed", ["--resume", str(args.out / "prefix/step-0007.pt")])):
        subprocess.run([*command, "--out", str(args.out / name), *options], check=True)
    verify(job, args.out, args.gates, args.first_stage)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--route", choices=("PIX", "AE", "KL", "VQ"), required=True)
    for name in ("gates", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--first-stage", type=Path)
    compare(parser.parse_args())
