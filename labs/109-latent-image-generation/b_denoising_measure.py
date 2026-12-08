"""Measure the registered eight noise levels using identical inputs for raw/EMA and given/null conditions."""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from b_diffusion_train import DiffusionRun
from b_first_train import LAB, MATERIAL, digest, job_table, read, save_json, setup, tensor_sha
from b_models import FirstStage, seeded


def encode_split(images, encoder, route, batch):
    if encoder is None:
        return images, None
    h = torch.cat([encoder.encoder(x) for x in images.split(batch)])
    if route == "KL":
        mean, logvar = h.chunk(2, dim=1)
        return mean, logvar.clamp(-12, 4)
    return h, None


def squared_errors(prediction, noise):
    residual = prediction.astype(np.float64) - noise
    squares = np.square(residual).reshape(len(noise), -1)
    sse = squares.sum(axis=1)
    return dict(squared_error_sum=float(sse.sum()), coordinates=squares.size,
                mse=float(sse.sum() / squares.size), per_image_mse=(sse / squares.shape[1]).tolist())


@torch.inference_mode()
def measure(args):
    jobs = job_table()
    task = jobs[args.job]
    route, seed = task["route"], task["seed"]
    training = jobs[f"DT-{route}-{seed}"]
    folder = args.train / training["id"]
    receipt = read(folder / "report.json")
    if receipt["job"] != training["id"] or receipt["status"] != "complete" or receipt["completed"] != training["optimizer_updates"]:
        raise ValueError("Complete the matching registered training job before evaluating")
    setup(seed)
    run = DiffusionRun(training, args.gates, args.first_stage)
    step = folder / f"step-{receipt['completed']:04d}.pt"
    run.restore(step)
    run.model.eval()
    if run.completed != receipt["completed"]:
        raise ValueError("Expected the final raw and EMA states")
    encoder = None
    if route != "PIX":
        weights = args.first_stage / "train" / f"AT-{route}-{seed}" / "step-3000.pt"
        assert digest(weights) == run.binding["inputs"]["weights_sha256"]
        encoder = FirstStage(route).eval().requires_grad_(False)
        encoder.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True)["raw"])
    design = read(LAB / "b-design-v1.json")["evaluation"]
    material = {Path(a["path"]).name: a["sha256"] for a in read(MATERIAL / "report.json")["artifacts"]}
    batch = design["batch"]
    result = {}
    args.out.mkdir(parents=True, exist_ok=False)
    for split in design["reconstruction_splits"]:
        pixel_path, labels_path = (MATERIAL / (split + ext) for ext in (".npy", ".jsonl"))
        assert all(digest(p) == material[p.name] for p in (pixel_path, labels_path))
        images = torch.from_numpy(np.load(pixel_path)).permute(0, 3, 1, 2).contiguous().float() / 127.5 - 1
        rows = [json.loads(line) for line in labels_path.read_bytes().splitlines()]
        attrs = torch.tensor([[r[k + "_index"] for k in ("color", "shape", "position")] for r in rows])
        mean, logvar = encode_split(images, encoder, route, batch)
        if split == "train":
            assert torch.equal(mean, run.source)
            if logvar is not None:
                assert torch.equal(logvar, run.logvar)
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
            noisy = run.mix(clean * run.scale, k, noise)
            scores = {"zero": squared_errors(np.zeros_like(arrays["noise"]), arrays["noise"])}
            for weight in design["denoising_weights"]:
                model = run.model if weight == "raw" else run.ema
                for condition in design["denoising_conditions"]:
                    drop = torch.full((len(attrs),), condition == "null", dtype=torch.bool)
                    chunks = zip(noisy.split(batch), k.split(batch), attrs.split(batch), drop.split(batch), strict=True)
                    key = weight + "_" + condition
                    arrays[key] = torch.cat([model(*inputs) for inputs in chunks]).numpy()
                    scores[key] = squared_errors(arrays[key], arrays["noise"])
            archive = args.out / f"{split}-t{t:03d}.npz"
            np.savez_compressed(archive, **arrays)
            by_time[t] = dict(noisy_sha256=tensor_sha(noisy), array_sha256=digest(archive),
                              noise_sha256=tensor_sha(noise), posterior_sha256=tensor_sha(xi) if logvar is not None else None,
                              scores=scores)
        keys = next(iter(by_time.values()))["scores"]
        averages = {key: float(np.mean([v["scores"][key]["mse"] for v in by_time.values()])) for key in keys}
        result[split] = dict(ids=[r["id"] for r in rows], mean_over_eight_times=averages, by_time=by_time)
    proof = dict(job=task["id"], source=digest(Path(__file__)), checkpoint_sha256=digest(step),
                 training_receipt=digest(folder / "report.json"), binding=run.binding, results=result,
                 dev_ema_given_below_zero=result["dev"]["mean_over_eight_times"]["ema_given"] < result["dev"]["mean_over_eight_times"]["zero"])
    save_json(args.out / "report.json", proof)
    print(task["id"], result["dev"]["mean_over_eight_times"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", choices=[n for n, j in job_table().items() if j["group"] == "DE"], required=True)
    for name in ("train", "gates", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--first-stage", type=Path)
    measure(parser.parse_args())
