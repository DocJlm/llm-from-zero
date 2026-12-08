"""Verify registered DT training inputs and the eight-level DE evaluation using the saved tensors."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / "labs/109-latent-image-generation"
sys.path.insert(0, str(LAB))
from b_first_train import MATERIAL, digest, read, setup, tensor_sha
from b_models import Denoiser, FirstStage


def stream(*parts):
    key = "|".join(("Lab109/v1", *map(str, parts))).encode()
    seed = int.from_bytes(hashlib.sha256(key).digest()[:8], "big") % (2**63)
    return torch.Generator().manual_seed(seed)


def check_training(folder, state, route, seed):
    report = read(folder / "report.json")
    assert report["status"] == "complete" and report["completed"] == state["completed"] == 6000
    assert digest(folder/"trace.jsonl") == report["trace_sha256"]
    generators = {key: stream("stream", route + "-diff", seed, key) for key in ("indices", "posterior", "time", "noise", "drop")}
    shape = (24, 3, 32, 32) if route == "PIX" else (24, 4, 8, 8)
    lines = (folder/"trace.jsonl").read_bytes().splitlines()
    assert len(lines) == 6000
    dropped = 0
    for step_no, line in enumerate(lines, 1):
        row = json.loads(line)
        idx = torch.randint(216, (24,), generator=generators["indices"])
        k = torch.randint(256, (24,), generator=generators["time"])
        eps = torch.randn(shape, generator=generators["noise"])
        mask = torch.rand(24, generator=generators["drop"]) < .1
        assert row["step"] == step_no and math.isfinite(row["loss"]) and math.isfinite(row["preclip_norm"])
        assert [row[n] for n in ("indices", "time", "noise", "drop")] == [tensor_sha(v) for v in (idx, k, eps, mask)]
        if route == "KL":
            assert row["posterior"] == tensor_sha(torch.randn(shape, generator=generators["posterior"]))
        else:
            assert row["posterior"] is None
        assert int(mask.sum()) == row["dropped"]
        dropped += row["dropped"]
    assert all(torch.equal(g.get_state(), state["streams"][n]) for n, g in generators.items())
    assert len(state["raw"]) == len(state["ema"]) == len(state["adam"]["state"]) == 70
    assert all(v["step"].item() == 6000 for v in state["adam"]["state"].values())
    return dropped


@torch.inference_mode()
def check(args):
    route, seed = args.route, args.seed
    setup(seed)
    train = args.record / "train" / f"DT-{route}-{seed}"
    folder = (args.evaluation or args.record / "evaluation") / f"DE-{route}-{seed}"
    de = read(folder / "report.json")
    final = train / "step-6000.pt"
    assert digest(final) == de["checkpoint_sha256"] == read(train/"report.json")["checkpoints"][final.name]
    state = torch.load(final, weights_only=True, map_location="cpu")
    assert state["binding"] == de["binding"] and state["job"] == train.name
    dropped = check_training(train, state, route, seed)
    nets = {}
    for weight in ("raw", "ema"):
        nets[weight] = Denoiser(3 if route == "PIX" else 4).eval()
        nets[weight].load_state_dict(state[weight])
    encoder = None
    if route != "PIX":
        path = args.first_stage / "train" / f"AT-{route}-{seed}/step-3000.pt"
        assert digest(path) == state["binding"]["inputs"]["weights_sha256"]
        encoder = FirstStage(route).eval()
        encoder.load_state_dict(torch.load(path, weights_only=True, map_location="cpu")["raw"])
    shape = (3, 32, 32) if route == "PIX" else (4, 8, 8)
    values = predictions = 0
    for split, n in (("train", 216), ("dev", 72), ("combination_holdout", 96)):
        report = de["results"][split]
        rows = [json.loads(line) for line in (MATERIAL/(split+".jsonl")).read_bytes().splitlines()]
        assert report["ids"] == [r["id"] for r in rows] and len(rows) == n
        attrs = torch.tensor([[r[key + "_index"] for key in ("color","shape","position")] for r in rows])
        x = torch.from_numpy(np.load(MATERIAL/(split+".npy"))).permute(0,3,1,2).contiguous().float() / 127.5 - 1
        saved_means = {key: [] for key in report["mean_over_eight_times"]}
        for t in (1, 2, 8, 32, 64, 128, 192, 256):
            metrics = report["by_time"][str(t)]
            p = folder / f"{split}-t{t:03d}.npz"
            assert digest(p) == metrics["array_sha256"]
            noise = torch.randn((n,*shape), generator=stream("eval",seed,route,split,t,"noise"))
            posterior = torch.randn((n,*shape), generator=stream("eval",seed,route,split,t,"posterior")) if route == "KL" else None
            alpha = torch.tensor(math.prod(1 - (.0001 + .0999*k/255) for k in range(t)),dtype=torch.float32)
            with np.load(p) as array:
                assert np.array_equal(noise.numpy(),array["noise"]) and tensor_sha(noise) == metrics["noise_sha256"]
                if posterior is not None:
                    assert np.array_equal(posterior.numpy(),array["posterior"]) and tensor_sha(posterior)==metrics["posterior_sha256"]
                else:
                    assert "posterior" not in array and metrics["posterior_sha256"] is None
                noisy_batches = []
                for i in range(0,n,32):
                    part = slice(i,i+32)
                    if encoder is None:
                        z = x[part]
                    else:
                        encoded = encoder.encode(x[part], None if posterior is None else posterior[part])
                        z = encoded["encoded" if route=="VQ" else "latent"] * state["binding"]["inputs"]["runtime_scale"]
                    noisy = alpha.sqrt()*z + (1-alpha).sqrt()*noise[part]
                    noisy_batches.append(noisy)
                    k = torch.full((len(noisy),),t-1)
                    for weight, net in nets.items():
                        for condition in ("given","null"):
                            pred = net(noisy,k,attrs[part],torch.full((len(k),),condition=="null"))
                            assert np.array_equal(pred.numpy(),array[weight+"_"+condition][part])
                            predictions += len(noisy)
                assert tensor_sha(torch.cat(noisy_batches)) == metrics["noisy_sha256"]
                for key, stats in metrics["scores"].items():
                    errors = -noise.numpy().astype(np.float64)
                    if key != "zero":
                        errors += array[key]
                    flattened = errors.reshape(n,-1)
                    by_row = np.einsum("ij,ij->i",flattened,flattened) / flattened.shape[1]
                    assert np.allclose(by_row,stats["per_image_mse"],rtol=1e-12,atol=1e-14)
                    assert stats["coordinates"] == errors.size and abs(by_row.mean() - stats["mse"]) < 1e-12
                    assert math.isclose(stats["squared_error_sum"],by_row.sum()*flattened.shape[1],rel_tol=1e-12)
                    saved_means[key].append(float(by_row.mean()))
                    values += n
        for key, samples in saved_means.items():
            assert abs(sum(samples)/8-report["mean_over_eight_times"][key]) < 1e-12
    return dict(job=de["job"], verified_train_steps=6000, condition_drops_in_144000_presentations=dropped,
                verified_prediction_images=predictions, verified_per_image_errors_including_zero=values,
                dev=de["results"]["dev"]["mean_over_eight_times"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", type=Path, default=HERE/"part16-conditional-diffusion")
    p.add_argument("--evaluation", type=Path, help="Optional directory containing newly reproduced DE jobs")
    p.add_argument("--first-stage", type=Path, default=HERE/"part16-first-stage")
    p.add_argument("--seed", type=int, default=101)
    p.add_argument("--route", choices=("PIX","AE","KL","VQ"), required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    result = check(a)
    a.out.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(result)
