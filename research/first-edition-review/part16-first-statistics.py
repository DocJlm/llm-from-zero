"""Recount Lab109 reconstructions, then estimate variation across the three training runs."""
import argparse
import json
from math import isclose
from pathlib import Path
from statistics import fmean, stdev

HERE = Path(__file__).resolve().parent
SEEDS = (101, 202, 303)
SPLITS = {"train": 216, "dev": 72, "combination_holdout": 96}
FLAGS = ("accepted", "condition", "detail", "color", "shape", "position")
REGIONS = ("all", "foreground", "detail", "background")


def read(path):
    return json.loads(path.read_bytes())


def stats(values):
    # Keep the denominator visible if a continuous quantity is missing.
    present = [v for v in values if v is not None]
    return dict(values=values, n=len(present), mean=fmean(present) if present else None,
                sample_sd=stdev(present) if len(present) > 1 else None)


def score(rows):
    finite = [r["mse"] for r in rows if r["mse"] is not None]
    measures = {k:sum(bool(row[k]) for row in rows) for k in FLAGS}
    for k in FLAGS:
        measures[k + "_rate"] = measures[k] / len(rows)
    for region in REGIONS:
        measures["mse_" + region] = fmean(m[region] for m in finite) if finite else None
    return dict(rows=len(rows), finite_rows=len(finite), missing_mse=len(rows)-len(finite), **measures)


def recount(folder, split, view, expected, ids):
    rows = read(folder / f"{split}-{view}.json")
    assert len(rows) == expected["rows"] == SPLITS[split]
    order = [r["id"] for r in rows]
    reference_ids = ids.setdefault(split, order)
    assert len(set(order)) == len(rows) and reference_ids == order
    actual = score(rows)
    assert all(actual[k] == expected["counts"][k] for k in FLAGS)
    assert all(actual[k] == expected[k] for k in ("finite_rows", "missing_mse"))
    for region in REGIONS:
        observed = actual["mse_" + region]
        prior = expected["mse"][region]
        if prior is None or observed is None:
            assert observed is prior
        else:
            assert isclose(observed, prior, rel_tol=1e-12, abs_tol=1e-15)
    return rows, actual


def posterior_scores(path, draws):
    # First estimate each image's loss over its own draws. Then average over images.
    per_image = read(path)
    assert len(draws) == 4 and len(per_image) == len(draws[0])
    finite_image_means = []
    for row, samples in zip(per_image, zip(*draws, strict=True), strict=True):
        assert row["id"] == samples[0]["id"] and row["planned"] == 4
        valid = [x["mse"] for x in samples if x["mse"] is not None]
        assert len(valid) == row["finite"]
        if valid:
            means = {k:fmean(v[k] for v in valid) for k in REGIONS}
            assert all(isclose(row["mse"][k], means[k], abs_tol=1e-15, rel_tol=1e-12) for k in REGIONS)
            finite_image_means.append(means)
    pooled = score([r for draw in draws for r in draw])
    pooled["images_with_finite_draws"] = len(finite_image_means)
    for region in REGIONS:
        values = [r[region] for r in finite_image_means]
        pooled["mse_" + region] = fmean(values) if values else None
    return pooled


def summarize(record):
    checks = {}
    for seed in SEEDS:
        name = "independent.json" if seed == 101 else f"independent-{seed}.json"
        for item in read(record / name):
            assert item["seed"] == seed and item["training_cache_rows"] == 216
            checks[item["route"], seed] = item
    ids = {}
    results = {}
    total = 0
    for route in ("AE", "KL", "VQ"):
        route_data = {}
        weights = []
        for seed in SEEDS:
            folder = record / "evaluation" / f"AR-{route}-{seed}"
            report = read(folder / "report.json")
            trained = read(record / "train" / f"AT-{route}-{seed}" / "report.json")
            assert trained["status"] == "complete" and trained["completed"] == 3000 and trained["seed"] == seed
            assert report["job"] == folder.name
            checkpoint = trained["checkpoints"]["step-3000.pt"]
            assert checks[route, seed]["fixed_checkpoint"] == report["checkpoint_sha256"] == checkpoint
            weights.append(checkpoint)
            n = 0
            for split, count in SPLITS.items():
                views = report["result"][split]
                draws = []
                target = route_data.setdefault(split, {})
                expected_views = ["mode"] + ([f"draw{i}" for i in range(4)] if route == "KL" else [])
                assert set(expected_views) == set(views)
                for view in expected_views:
                    rows, metrics = recount(folder, split, view, views[view], ids)
                    target.setdefault(view, []).append(metrics)
                    n += count
                    if view != "mode":
                        draws.append(rows)
                if draws:
                    pooled = posterior_scores(folder / f"{split}-posterior-mean-errors.json", draws)
                    target.setdefault("posterior_four_draws", []).append(pooled)
            assert checks[route,seed]["checked_reconstructions"] == n
            total += n
        assert len(set(weights)) == len(SEEDS)
        results[route] = {}
        for split, variants in route_data.items():
            results[route][split] = {}
            for view, records in variants.items():
                assert len(records) == len(SEEDS)
                results[route][split][view] = {key:stats([v[key] for v in records]) for key in records[0]}
    assert total == 8064
    return dict(training_seeds=SEEDS, sd_denominator="n-1 across training seeds", image_counts=SPLITS,
                scored_reconstructions=total, kl_draws_per_image=4, results=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, default=HERE / "part16-first-stage")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    summary = summarize(args.record)
    args.out.write_bytes((json.dumps(summary, indent=2, allow_nan=False) + "\n").encode())
    print(summary["scored_reconstructions"], "reconstructions")
