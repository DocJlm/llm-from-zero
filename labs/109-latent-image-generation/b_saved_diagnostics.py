"""Lab109 inference-only evaluation of the archived four seed-101 denoisers.

Place alongside b_denoising_measure.py in the denoising-diagnostics package.
This entry point reads the final weights only. It cannot resume training.
"""
import argparse
import json
import platform
import sys
from pathlib import Path

import numpy as np
import torch

from b_first_train import LAB, MATERIAL, digest, job_table, read, save_json, setup, tensor_sha
from b_models import Denoiser, FirstStage, seeded
from b_denoising_measure import encode_split, squared_errors
from b_diffusion_train import load_inputs


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verified_checkpoint(training, record, first_stage):
    """Keep the original training identity separate from this evaluation environment."""
    route = training["route"]
    folder = record / "train" / training["id"]
    receipt = read(folder / "report.json")
    step = folder / "step-6000.pt"
    require(receipt["job"] == training["id"] and receipt["status"] == "complete"
            and receipt["completed"] == training["optimizer_updates"] == 6000
            and receipt["seed"] == training["seed"] == 101, "Incomplete or mismatched training job")
    require(digest(step) == receipt["checkpoints"][step.name], "Final checkpoint changed")
    require(digest(folder / "trace.jsonl") == receipt["trace_sha256"], "Training trace changed")
    binding = receipt["binding"]
    require(binding["route"] == route, "Wrong model route")
    kind = "PIX-denoiser" if route == "PIX" else "LAT-denoiser"
    gate_path = record / "gates" / ("G-" + kind) / "report.json"
    require(digest(gate_path) == binding["gate_sha256"], "Construction report changed")
    gate = read(gate_path)
    require(gate["job"] == "G-" + kind and gate["passed"] and gate["identical_reload"]
            and gate["environment"] == binding["environment"], "Original construction identity mismatch")
    names = {"b_gate.py", "b_models.py", "b-plan-v1.json", "b-layout-v1.json", "b-design-v1.json",
             "b_first_train.py", "b_diffusion_train.py"}
    require(set(binding["sources"]) == names, "Unexpected training sources")
    for name in names:
        require(digest(LAB / name) == binding["sources"][name], "Source mismatch: " + name)
    require(digest(MATERIAL / "report.json") == binding["material_report_sha256"]
            == gate["material_report_sha256"], "Material receipt mismatch")
    for name in ("train.npy", "train.jsonl"):
        require(digest(MATERIAL / name) == binding["materials"][name], "Input mismatch: " + name)
    state = torch.load(step, weights_only=True, map_location="cpu")
    require(state["job"] == training["id"] and state["seed"] == 101 and state["completed"] == 6000
            and state["binding"] == binding, "Saved state does not match the training receipt")
    spec = read(LAB / "b-design-v1.json")["diffusion"]
    beta = torch.linspace(spec["beta_start"], spec["beta_end"], spec["T"], dtype=torch.float64)
    abar = (1 - beta).cumprod(0)
    labels = [json.loads(line) for line in (MATERIAL / "train.jsonl").read_bytes().splitlines()]
    source, logvar, identity = load_inputs(route, 101, first_stage, labels, abar[-1].item(),
                                          binding["material_report_sha256"])
    require(binding["inputs"] == identity, "Training cache or scale changed")
    models = {}
    for key in ("raw", "ema"):
        net = Denoiser(source.shape[1])
        net.load_state_dict(state[key], strict=True)
        models[key] = net.eval().requires_grad_(False)
    return folder, step, binding, source, logvar, abar, models


@torch.inference_mode()
def evaluate(route, dest):
    seed = 101
    setup(seed)
    jobs = job_table()
    task = jobs[f"DE-{route}-{seed}"]
    record = LAB.parents[1] / "research/first-edition-review/part16-conditional-diffusion"
    first_stage = record.parent / "part16-first-stage"
    training = jobs[f"DT-{route}-{seed}"]
    folder, step, binding, train_source, train_logvar, abar, models = verified_checkpoint(training, record, first_stage)
    encoder = None
    if route != "PIX":
        weights = first_stage / "train" / f"AT-{route}-{seed}" / "step-3000.pt"
        assert digest(weights) == binding["inputs"]["weights_sha256"]
        encoder = FirstStage(route).eval().requires_grad_(False)
        encoder.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True)["raw"])
    design = read(LAB / "b-design-v1.json")["evaluation"]
    material = {Path(a["path"]).name: a["sha256"] for a in read(MATERIAL / "report.json")["artifacts"]}
    batch = design["batch"]
    result = {}
    dest.mkdir(parents=True, exist_ok=False)
    for split in design["reconstruction_splits"]:
        pixel_path, labels_path = (MATERIAL / (split + ext) for ext in (".npy", ".jsonl"))
        assert all(digest(p) == material[p.name] for p in (pixel_path, labels_path))
        images = torch.from_numpy(np.load(pixel_path)).permute(0, 3, 1, 2).contiguous().float() / 127.5 - 1
        rows = [json.loads(line) for line in labels_path.read_bytes().splitlines()]
        attrs = torch.tensor([[r[k + "_index"] for k in ("color", "shape", "position")] for r in rows])
        mean, logvar = encode_split(images, encoder, route, batch)
        if split == "train":
            assert torch.equal(mean, train_source)
            if logvar is not None:
                assert torch.equal(logvar, train_logvar)
        by_time = {}
        for t in design["denoising_times"]:
            noise = torch.randn(mean.shape, generator=seeded("eval", seed, route, split, t, "noise"))
            arrays = dict(noise=noise.numpy())
            clean = mean
            if logvar is not None:
                xi = torch.randn(mean.shape, generator=seeded("eval", seed, route, split, t, "posterior"))
                arrays["posterior"] = xi.numpy()
                clean = mean + (logvar * .5).exp() * xi
            k = torch.full((len(mean),), t - 1, dtype=torch.int64)
            a = abar[k].float().view(-1, 1, 1, 1)
            noisy = a.sqrt() * (clean * binding["inputs"]["runtime_scale"]) + (1-a).sqrt() * noise
            scores = {"zero": squared_errors(np.zeros_like(arrays["noise"]), arrays["noise"])}
            for weight in design["denoising_weights"]:
                model = models[weight]
                for condition in design["denoising_conditions"]:
                    drop = torch.full((len(attrs),), condition == "null", dtype=torch.bool)
                    chunks = zip(noisy.split(batch), k.split(batch), attrs.split(batch), drop.split(batch), strict=True)
                    key = weight + "_" + condition
                    arrays[key] = torch.cat([model(*inputs) for inputs in chunks]).numpy()
                    scores[key] = squared_errors(arrays[key], arrays["noise"])
            archive = dest / f"{split}-t{t:03d}.npz"
            np.savez_compressed(archive, **arrays)
            by_time[t] = dict(noisy_sha256=tensor_sha(noisy), array_sha256=digest(archive),
                              noise_sha256=tensor_sha(noise), posterior_sha256=tensor_sha(xi) if logvar is not None else None,
                              scores=scores)
        keys = next(iter(by_time.values()))["scores"]
        averages = {key: float(np.mean([v["scores"][key]["mse"] for v in by_time.values()])) for key in keys}
        result[split] = dict(ids=[r["id"] for r in rows], mean_over_eight_times=averages, by_time=by_time)
    current = dict(python=platform.python_version(), os=platform.platform(), torch=str(torch.__version__),
                   numpy=np.__version__, device="cpu", threads=torch.get_num_threads(),
                   interpreter_sha256=digest(Path(sys._base_executable)))
    proof = dict(job=task["id"], source=digest(Path(__file__)), checkpoint_sha256=digest(step),
                 training_receipt=digest(folder / "report.json"), binding=binding, evaluation_environment=current,
                 resumed_training=False, results=result,
                 dev_ema_given_below_zero=result["dev"]["mean_over_eight_times"]["ema_given"] < result["dev"]["mean_over_eight_times"]["zero"])
    save_json(dest / "report.json", proof)
    print(task["id"], result["dev"]["mean_over_eight_times"])


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--route", choices=["PIX", "AE", "KL", "VQ"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    evaluate(args.route, args.out)
