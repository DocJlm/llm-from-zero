"""Recount both three-run tables and rerun the nine KL cells from the downloaded ZIP."""
import argparse
import csv
from importlib import import_module
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
REVIEW = Path("research/first-edition-review")
DE = REVIEW / "part16-conditional-diffusion"
BASE = Path("labs/109-latent-image-generation/results/b-training-repeats-v1")
PUBLIC = Path("docs/public/labs/training-repeats")
reader = import_module("part16-lab109-step-reader")


def repeat_table(root, script, reference, name):
    dest = root / name
    # Disable site packages for the exercises advertised as standard-library only.
    subprocess.run([sys.executable, "-S", "-B", "-X", "utf8", str(REVIEW / script), "--out", name],
                   cwd=root, check=True)
    assert dest.read_bytes() == (root / reference).read_bytes()
    return reader.read(dest)


def check_grid(root):
    script = REVIEW / "part16-kl-diagnostic-grid.py"
    subprocess.run([sys.executable, "-B", "-X", "utf8", str(script), "--out", "my-grid"], cwd=root, check=True)
    original = root / DE / "kl-dev64-grid"
    fresh = root / "my-grid"
    grid = reader.read(fresh / "grid.json")
    assert grid == reader.read(original / "grid.json")
    assert grid["split"] == "dev" and grid["time"] == 64 and len(grid["ids"]) == 72
    seeds = (101, 202, 303)
    assert len(grid["cells"]) == 9 and {(c["weights"], c["draw"]) for c in grid["cells"]} == {(w,d) for w in seeds for d in seeds}
    compared = 0
    with np.load(original / "predictions.npz") as prior, np.load(fresh / "predictions.npz") as new:
        assert prior.files == new.files and len(new.files) == 18
        for cell in grid["cells"]:
            row, col = cell["weights"], cell["draw"]
            assert cell["diagonal"] == (row == col)
            folder = root / DE / "evaluation" / f"DE-KL-{col}"
            source = reader.read(folder / "report.json")["results"]["dev"]["by_time"]["64"]
            assert source["noise_sha256"] == cell["noise_sha256"] and source["posterior_sha256"] == cell["posterior_sha256"]
            with np.load(folder / "dev-t064.npz") as arrays:
                noise = arrays["noise"].reshape(72, 256)
                for condition in ("ema_given", "ema_null"):
                    key = f"m{row}_d{col}_{condition}"
                    predicted = new[key]
                    assert predicted.shape == (72,4,8,8) and np.array_equal(predicted, prior[key])
                    if row == col:
                        assert np.array_equal(predicted, arrays[condition])
                    scores = cell["scores"][condition]
                    assert scores["coordinates"] == 18432
                    errors = []
                    for x,y in zip(predicted.reshape(72,256), noise, strict=True):
                        errors.append(math.fsum((float(a)-float(b))**2 for a,b in zip(x,y,strict=True))/256)
                    np.testing.assert_allclose(errors, scores["per_image_mse"], atol=1e-12, rtol=0)
                    assert abs(math.fsum(errors)/72 - scores["mse"]) < 1e-12
                    compared += len(errors)
    assert compared == 1296
    return compared


def check_generation(root):
    script = REVIEW / "part16-generation-statistics.py"
    subprocess.run([sys.executable, "-S", "-B", "-X", "utf8", str(script), "--routes", "AE", "KL", "VQ",
                    "--out", "my-generation"], cwd=root, check=True)
    dest = root / "my-generation"
    for name in ("summary.json","by-condition.csv"):
        assert (dest / name).read_bytes() == (root / DE / "latent-repeats" / name).read_bytes()
    summary = reader.read(dest / "summary.json")
    assert len(summary["per_job"]) == 72 and summary["totals"]["completed"] == 221184
    hits = {}
    for seed in (101,202,303):
        for sampling in (11,22):
            job = f"S-VQ-{seed}-n16-s1-r{sampling}"
            for file in sorted((root / DE / "samples" / job).glob("c*/slots.jsonl")):
                for row in map(json.loads,file.read_bytes().splitlines()):
                    if row["matched"]:
                        hits.setdefault(job,[]).append([row["slot"],row["nearest"]])
    assert hits == {"S-VQ-101-n16-s1-r22":[[1377,"B/c1s0p2/v06"]], "S-VQ-303-n16-s1-r11":[[1512,"B/c1s0p3/v04"]]}
    with (dest / "by-condition.csv").open(encoding="utf8",newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 3*2*2*(3*8+24*12)*3
    grouped = {}
    for row in rows:
        key = tuple(row[k] for k in ("route","steps","cfg_scale","scope","measure"))
        values = [float(row[f"train_{k}"]) for k in (101,202,303)]
        a,b,c = values
        assert abs((a+b+c)/3 - float(row["mean"])) < 1e-11
        variance = ((a-b)**2+(b-c)**2+(a-c)**2)/6
        assert abs(math.sqrt(variance)-float(row["sample_sd"])) < 1e-11
        group = grouped.setdefault(key,{})
        assert row["sampling_seed"] not in group
        group[row["sampling_seed"]] = values
    for group in grouped.values():
        assert group["22_minus_11"] == [y-x for x,y in zip(group["11"],group["22"],strict=True)]
    assert len(grouped) == 3744
    example, = [r for r in rows if (r["route"],r["steps"],r["cfg_scale"],r["scope"],r["measure"],r["sampling_seed"])
                == ("VQ","16","1","all","matched","22_minus_11")]
    assert [int(example[f"train_{k}"]) for k in (101,202,303)] == [1,0,-1]
    assert float(example["mean"]) == 0 and float(example["sample_sd"]) == 1
    return dict(scored_slots=221184,condition_groups=1728,table_rows=len(rows),paired_measures=len(grouped),vq_hits=hits,
                sampling_pairs=36,generated_images=0)


def verify(archive):
    with TemporaryDirectory(prefix="llm0-training-repeats-") as tmp:
        root = Path(tmp)
        meta = reader.unpack(archive, HERE / "part16-repeats-bundle.json", root)
        first = repeat_table(root, "part16-first-statistics.py", BASE / "summary.json", "my-reconstructions.json")
        de = repeat_table(root, "part16-denoising-statistics.py", PUBLIC / "denoising.json", "my-denoising.json")
        assert first["scored_reconstructions"] == 8064 and de["error_count"] == 184320
        compared = check_grid(root)
        generation = check_generation(root)
        return dict(archive=meta, standard_library_only_tables=3, reconstruction_rows=8064, generation=generation,
                    noise_errors_with_zero=184320, grid_predictions=compared, matched_coordinates=compared*256,
                    grid_cells=9, diagonal_cells=3, training_steps_performed=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    proof = verify(args.archive)
    args.out.write_bytes((json.dumps(proof, indent=2) + "\n").encode())
    print(proof)
