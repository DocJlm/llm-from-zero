"""Check the four input distributions and their training identities before denoising."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MATERIAL = ROOT / "labs/109-latent-image-generation/results/materials-first-v1"
RECORD = HERE / "part16-conditional-diffusion"


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def compare_gate(name):
    old = HERE / "part16-latent-gates" / name
    new = RECORD / "gates" / name
    earlier, current = (read(folder / "report.json") for folder in (old, new))
    fields = ("job", "source_rows", "material_report_sha256", "parameter_checks", "controls",
              "output_sha256", "terms", "loss", "sources", "identical_reload", "optimizer_updates")
    assert all(earlier[field] == current[field] for field in fields)
    assert current["passed"] and earlier["passed"] and current["optimizer_updates"] == 0
    with np.load(old / "probe.npz") as original, np.load(new / "probe.npz") as restored:
        assert original.files == restored.files
        for key in original.files:
            assert np.array_equal(original[key], restored[key])
        arrays = len(original.files)
    return {"gate": name, "tensors": len(current["parameter_checks"]), "equal_probe_arrays": arrays,
            "previous_receipt": digest(old / "report.json"), "current_receipt": digest(new / "report.json")}


def check(seed=101):
    gates = [compare_gate("G-" + kind + "-denoiser") for kind in ("PIX", "LAT")]
    pixel_file = MATERIAL / "train.npy"
    sources = {Path(a["path"]).name: a["sha256"] for a in read(MATERIAL / "report.json")["artifacts"]}
    assert digest(pixel_file) == sources["train.npy"]
    assert digest(MATERIAL / "train.jsonl") == sources["train.jsonl"]
    manifest = [json.loads(row) for row in (MATERIAL / "train.jsonl").read_bytes().splitlines()]
    expected = [dict(row=i, id=row["id"], pixel_sha256=row["pixel_sha256"]) for i,row in enumerate(manifest)]
    abar = math.prod(1 - (.0001 + .0999 * k / 255) for k in range(256))
    pixels = np.load(pixel_file).astype(np.float64) / 127.5 - 1
    assert len(expected) == len(pixels) == 216
    routes = {}
    for route in ("PIX", "AE", "KL", "VQ"):
        if route == "PIX":
            norm = np.square(pixels).sum(axis=(1, 2, 3)).mean()
            dimension = 3072
            source = digest(pixel_file)
        else:
            folder = HERE / "part16-first-stage/evaluation" / f"X-{route}-{seed}"
            trained = HERE / "part16-first-stage/train" / f"AT-{route}-{seed}"
            receipt = read(folder / "report.json")
            weights = read(trained / "report.json")
            assert receipt["job"] == folder.name and weights["job"] == trained.name
            assert weights["seed"] == seed and weights["status"] == "complete" and weights["completed"] == 3000
            assert receipt["binding"] == weights["binding"]
            assert digest(trained / "step-3000.pt") == weights["checkpoints"]["step-3000.pt"] == receipt["checkpoint_sha256"]
            stats = receipt["result"]
            assert digest(folder / "rows.json") == stats["rows_sha256"]
            assert stats["rows"] == len(expected) and read(folder / "rows.json") == expected
            assert digest(folder / "latents.npz") == stats["arrays_sha256"]
            with np.load(folder / "latents.npz") as latent:
                raw = latent["mean" if route == "KL" else "encoded"].astype(np.float64)
                assert raw.shape == (len(expected), 4, 8, 8)
                second = np.square(raw)
                if route == "KL":
                    second += np.exp(latent["logvar"].astype(np.float64))
                norm = second.sum(axis=(1, 2, 3)).mean() * stats["runtime_scale"] ** 2
            dimension = 256
            source = digest(folder / "report.json")
        value = float(.5 * (abar * norm + dimension * (-abar - math.log1p(-abar))))
        if route != "PIX":
            assert abs(value - stats["terminal_expected_kl"]) < 1e-12
        routes[route] = dict(rows=len(pixels), dimensions=dimension, source_sha256=source,
                             terminal_kl_nats_per_image=value, passes=value <= .01)
    return dict(seed=seed, gates=gates, terminal_abar=abar, threshold=.01, routes=routes,
                denoiser_training_updates=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, choices=(101, 202, 303), default=101)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = check(args.seed)
    filename = "input-check.json" if args.seed == 101 else f"input-check-{args.seed}.json"
    output = args.out or RECORD / filename
    output.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(result["routes"])
