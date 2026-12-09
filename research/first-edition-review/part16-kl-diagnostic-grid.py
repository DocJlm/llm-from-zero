"""Supplement to DE: cross three trained KL pairs with three fixed dev noise pairs at t=64.

Keep each encoder, latent scale and EMA denoiser together. Both the standard
posterior draw and additive diffusion noise change together along a row.
The diagonal must reproduce the registered diagnostic, including every coordinate
of the predicted noise tensors. No training or image generation is involved.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "labs/109-latent-image-generation"))
from b_first_train import MATERIAL, digest, read, save_json, setup, tensor_sha
from b_models import Denoiser, FirstStage, seeded
from b_denoising_measure import squared_errors

FIRST = HERE / "part16-first-stage"
DIFF = HERE / "part16-conditional-diffusion"
SEEDS = (101, 202, 303)
T = 64


def load_models(seed, report):
    encoder_file = FIRST / "train" / f"AT-KL-{seed}" / "step-3000.pt"
    model_file = DIFF / "train" / f"DT-KL-{seed}" / "step-6000.pt"
    training = read(model_file.parent / "report.json")
    assert report["job"] == f"DE-KL-{seed}" and training["status"] == "complete"
    assert report["training_receipt"] == digest(model_file.parent / "report.json")
    assert digest(model_file) == report["checkpoint_sha256"] == training["checkpoints"][model_file.name]
    inputs = report["binding"]["inputs"]
    assert digest(encoder_file) == inputs["weights_sha256"]
    encoder_state = torch.load(encoder_file, map_location="cpu", weights_only=True)
    model_state = torch.load(model_file, map_location="cpu", weights_only=True)
    assert encoder_state["job"] == f"AT-KL-{seed}" and encoder_state["completed"] == 3000
    assert model_state["job"] == training["job"] == f"DT-KL-{seed}" and model_state["completed"] == 6000
    assert model_state["binding"] == report["binding"] == training["binding"]
    encoder, model = FirstStage("KL").eval(), Denoiser(4).eval()
    encoder.load_state_dict(encoder_state["raw"])
    model.load_state_dict(model_state["ema"])
    return encoder, model, inputs["runtime_scale"]


def noise_pair(seed, original):
    pair = {}
    for field in ("noise", "posterior"):
        generator = seeded("eval", seed, "KL", "dev", T, field)
        pair[field] = torch.randn(72, 4, 8, 8, generator=generator)
        assert tensor_sha(pair[field]) == original[field + "_sha256"]
    return pair


def predict(models, pair, pixels, labels):
    encoder, denoiser, scale = models
    alpha = torch.tensor(math.prod(1 - (.0001 + .0999 * i / 255) for i in range(T)), dtype=torch.float32)
    parts = {"noisy": [], "ema_given": [], "ema_null": []}
    for start in range(0, len(pixels), 32):
        take = slice(start, start + 32)
        z = encoder.encode(pixels[take], pair["posterior"][take])["latent"] * scale
        noisy = alpha.sqrt() * z + (1 - alpha).sqrt() * pair["noise"][take]
        parts["noisy"].append(noisy)
        times = torch.full((len(z),), T - 1)
        for name in ("ema_given", "ema_null"):
            drop = torch.full((len(z),), name == "ema_null")
            parts[name].append(denoiser(noisy, times, labels[take], drop))
    return {key:torch.cat(chunks) for key,chunks in parts.items()}


@torch.inference_mode()
def run(out):
    setup(101)
    hashes = {Path(a["path"]).name:a["sha256"] for a in read(MATERIAL / "report.json")["artifacts"]}
    for name in ("dev.npy", "dev.jsonl"):
        assert digest(MATERIAL / name) == hashes[name]
    images = torch.from_numpy(np.load(MATERIAL / "dev.npy")).permute(0,3,1,2).contiguous().float() / 127.5 - 1
    rows = [json.loads(s) for s in (MATERIAL / "dev.jsonl").read_bytes().splitlines()]
    ids = [r["id"] for r in rows]
    labels = torch.tensor([[r[key + "_index"] for key in ("color","shape","position")] for r in rows])
    assert len(ids) == len(images) == 72
    folders = {s:DIFF / "evaluation" / f"DE-KL-{s}" for s in SEEDS}
    reports = {s:read(p / "report.json") for s,p in folders.items()}
    reference = {s:d["results"]["dev"]["by_time"][str(T)] for s,d in reports.items()}
    pairs = {s:noise_pair(s,reference[s]) for s in SEEDS}
    result = []
    tensors = {}
    for seed, report in reports.items():
        assert report["results"]["dev"]["ids"] == ids
        models = load_models(seed, report)
        for draw, pair in pairs.items():
            prediction = predict(models, pair, images, labels)
            noise = pair["noise"].numpy()
            scores = {}
            for name in ("ema_given", "ema_null"):
                values = prediction[name].numpy()
                tensors[f"m{seed}_d{draw}_{name}"] = values
                scores[name] = squared_errors(values, noise)
                assert scores[name]["coordinates"] == 18432
            if seed == draw:
                prior = reference[seed]
                path = folders[seed] / "dev-t064.npz"
                assert prior["array_sha256"] == digest(path)
                assert prior["noisy_sha256"] == tensor_sha(prediction["noisy"])
                with np.load(path) as archive:
                    for name in scores:
                        assert np.array_equal(archive[name], prediction[name].numpy())
                        assert prior["scores"][name] == scores[name]
            result.append(dict(weights=seed, draw=draw, diagonal=seed==draw, scores=scores,
                               noisy_sha256=tensor_sha(prediction["noisy"]),
                               noise_sha256=tensor_sha(pair["noise"]), posterior_sha256=tensor_sha(pair["posterior"])))
    out.mkdir(parents=True, exist_ok=False)
    np.savez_compressed(out / "predictions.npz", **tensors)
    save_json(out / "grid.json", dict(route="KL", split="dev", time=T, ids=ids, seeds=SEEDS, cells=result,
              supplemental=True, predictions_sha256=digest(out / "predictions.npz")))
    for cell in result:
        print(cell["weights"], cell["draw"], cell["scores"]["ema_given"]["mse"], cell["scores"]["ema_null"]["mse"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
