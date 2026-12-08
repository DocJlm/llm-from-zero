"""Check the four seed-101 input distributions before attempting denoiser recovery."""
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


def check():
    gates = [compare_gate("G-" + kind + "-denoiser") for kind in ("PIX", "LAT")]
    pixel_file = MATERIAL / "train.npy"
    sources = {Path(a["path"]).name: a["sha256"] for a in read(MATERIAL / "report.json")["artifacts"]}
    assert digest(pixel_file) == sources["train.npy"]
    abar = math.prod(1 - (.0001 + .0999 * k / 255) for k in range(256))
    pixels = np.load(pixel_file).astype(np.float64) / 127.5 - 1
    routes = {}
    for route in ("PIX", "AE", "KL", "VQ"):
        if route == "PIX":
            norm = np.square(pixels).sum(axis=(1, 2, 3)).mean()
            dimension = 3072
            source = digest(pixel_file)
        else:
            folder = HERE / "part16-first-stage/evaluation" / f"X-{route}-101"
            stats = read(folder / "report.json")["result"]
            assert digest(folder / "latents.npz") == stats["arrays_sha256"]
            with np.load(folder / "latents.npz") as latent:
                raw = latent["mean" if route == "KL" else "encoded"].astype(np.float64)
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
    return dict(seed=101, gates=gates, terminal_abar=abar, threshold=.01, routes=routes,
                denoiser_training_updates=0)


if __name__ == "__main__":
    result = check()
    (RECORD / "input-check.json").write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(result["routes"])
