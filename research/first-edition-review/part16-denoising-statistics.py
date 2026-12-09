"""Recount the registered DE scores. Pair conditions before computing between-run variation."""
import argparse
from hashlib import sha256
from importlib import import_module
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import fmean

reconstruction = import_module("part16-first-statistics")
HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / "labs/109-latent-image-generation"
RECORD = HERE / "part16-conditional-diffusion"
WEIGHTS = ("raw", "ema")
KEYS = ("zero", "raw_given", "raw_null", "ema_given", "ema_null")


def paired_scores(columns):
    result = {name:fmean(values) for name,values in columns.items()}
    for weight in WEIGHTS:
        given = columns[weight + "_given"]
        empty = columns[weight + "_null"]
        differences = [a-b for a,b in zip(empty, given, strict=True)]
        result[weight + "_gain"] = fmean(differences)
        result[weight + "_wins"] = sum(d > 0 for d in differences)
        result[weight + "_ties"] = differences.count(0)
        assert isclose(result[weight + "_gain"], fmean(empty)-fmean(given), abs_tol=1e-14)
    return result


def recount_split(group, count, coordinates, times):
    assert len(group["ids"]) == len(set(group["ids"])) == count
    assert list(group["by_time"]) == times
    observations = {key:[] for key in KEYS}
    output = {}
    for t in times:
        scores = group["by_time"][t]["scores"]
        columns = {}
        for key in KEYS:
            measurement = scores[key]
            values = measurement["per_image_mse"]
            assert len(values) == count and all(isfinite(x) and x >= 0 for x in values)
            assert measurement["coordinates"] == count * coordinates
            assert isclose(fmean(values), measurement["mse"], rel_tol=1e-12)
            assert isclose(measurement["mse"] * count * coordinates, measurement["squared_error_sum"], rel_tol=1e-12)
            observations[key].append(values)
            columns[key] = values
        output[t] = paired_scores(columns)
    # At the eight-time setting, decide which condition wins only after pairing by image.
    by_image = {key:[fmean(row) for row in zip(*values, strict=True)] for key,values in observations.items()}
    output["mean"] = paired_scores(by_image)
    for key in KEYS:
        assert isclose(output["mean"][key], group["mean_over_eight_times"][key], rel_tol=1e-12)
    return output


def recount_run(record, route, seed, times, ids):
    folder = record / "evaluation" / f"DE-{route}-{seed}"
    report = reconstruction.read(folder / "report.json")
    check = reconstruction.read(folder / "recheck.json")
    prior = record / "train" / f"DT-{route}-{seed}" / "report.json"
    training = reconstruction.read(prior)
    assert training["job"] == prior.parent.name and report["job"] == check["job"] == folder.name
    assert report["training_receipt"] == sha256(prior.read_bytes()).hexdigest()
    assert report["binding"] == training["binding"]
    assert report["checkpoint_sha256"] == training["checkpoints"]["step-6000.pt"]
    assert training["status"] == "complete" and training["completed"] == check["verified_train_steps"] == 6000
    assert check["verified_prediction_images"] == 12288 and check["verified_per_image_errors_including_zero"] == 15360
    data = {}
    for split,count in reconstruction.SPLITS.items():
        group = report["results"][split]
        reference = ids.setdefault(split, group["ids"])
        assert group["ids"] == reference
        data[split] = recount_split(group, count, 3072 if route == "PIX" else 256, times)
    for key in KEYS:
        assert isclose(check["dev"][key], data["dev"]["mean"][key], abs_tol=1e-12)
    assert report["dev_ema_given_below_zero"] == (data["dev"]["mean"]["ema_given"] < data["dev"]["mean"]["zero"])
    return data


def summarize(record):
    design = reconstruction.read(LAB / "b-design-v1.json")
    times = [str(t) for t in design["evaluation"]["denoising_times"]]
    assert len(times) == 8
    ids = {}
    results = {}
    for route in ("PIX", "AE", "KL", "VQ"):
        runs = [recount_run(record, route, seed, times, ids) for seed in reconstruction.SEEDS]
        results[route] = {}
        for split in reconstruction.SPLITS:
            results[route][split] = {}
            for time in [*times, "mean"]:
                cells = [r[split][time] for r in runs]
                results[route][split][time] = {key:reconstruction.stats([c[key] for c in cells]) for key in cells[0]}
    return dict(seeds=reconstruction.SEEDS, splits=reconstruction.SPLITS, times=times, results=results,
                unit="A training run and its registered evaluation draws. Sample SD across three runs.",
                gain="Empty-condition MSE minus given-condition MSE. Wins count positive per-image differences.",
                error_count=len(results)*len(reconstruction.SEEDS)*sum(reconstruction.SPLITS.values())*len(times)*len(KEYS))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, default=RECORD)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    summary = summarize(args.record)
    args.out.write_bytes((json.dumps(summary, indent=2, allow_nan=False) + "\n").encode())
    print(summary["error_count"], "per-image error values including the zero baseline")
