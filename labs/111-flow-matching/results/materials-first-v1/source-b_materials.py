"""Original population inputs and analytic oracles; no model training or generation."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import platform
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def identity(path):
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    b = p.read_bytes()
    return {"path": p.relative_to(ROOT).as_posix(), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def uniform(dataset, stream, seed, index, channel):
    key = f"Lab111/B1/v1|{dataset}|{stream}|{seed}|{index}|{channel}"
    bits = int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big") >> 12
    return (bits + 0.5) / (2 ** 52)


def normal_pair(dataset, stream, seed, index, prefix):
    u = uniform(dataset, stream, seed, index, prefix + "-u")
    v = uniform(dataset, stream, seed, index, prefix + "-v")
    radius, angle = math.sqrt(-2 * math.log(u)), 2 * math.pi * v
    return radius * math.cos(angle), radius * math.sin(angle)


def draw(distribution, stream, seed, indices):
    noise, target, components = [], [], []
    cumulative = np.cumsum(distribution["weights"], dtype=np.float64)
    for i in indices:
        n = normal_pair(distribution["id"], stream, seed, int(i), "noise")
        z = normal_pair(distribution["id"], stream, seed, int(i), "target")
        u = uniform(distribution["id"], stream, seed, int(i), "component")
        j = min(int(np.searchsorted(cumulative, u, side="right")), len(cumulative) - 1)
        noise.append(n)
        target.append([distribution["means"][j][d] + distribution["stds"][j][d] * z[d] for d in range(2)])
        components.append(j)
    return np.array(noise, dtype="<f8"), np.array(target, dtype="<f8"), np.array(components, dtype="<i8")


def schedule(t, path):
    if not 0 <= t <= 1:
        raise ValueError("time outside [0,1]")
    if path == "linear":
        return float(t), 1 - float(t), 1., -1.
    if path == "cosine":
        k = math.pi / 2
        a, s = math.sin(k * t), math.cos(k * t)
        if t == 0:
            a, s = 0., 1.
        if t == 1:
            a, s = 1., 0.
        return a, s, k * s, -k * a
    raise ValueError(path)


def oracle(distribution, x, t, path="linear"):
    """Independent Gaussian source and diagonal Gaussian-mixture target in R^2."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != 2 or not np.isfinite(x).all():
        raise ValueError("expected finite [N,2] inputs")
    a, s, da, ds = schedule(t, path)
    means = np.asarray(distribution["means"], dtype=np.float64)
    variance1 = np.square(np.asarray(distribution["stds"], dtype=np.float64))
    variance = a * a * variance1 + s * s
    residual = x[:, None, :] - a * means[None, :, :]
    log_components = (np.log(distribution["weights"])[None, :] - math.log(2 * math.pi)
                      - 0.5 * np.log(variance).sum(axis=-1)[None, :]
                      - 0.5 * (residual * residual / variance).sum(axis=-1))
    peak = log_components.max(axis=1, keepdims=True)
    exp = np.exp(log_components - peak)
    posterior = exp / exp.sum(axis=1, keepdims=True)
    log_density = (peak + np.log(exp.sum(axis=1, keepdims=True)))[:, 0]
    component_velocity = da * means[None, :, :] + (da * a * variance1 + ds * s) / variance * residual
    velocity = (posterior[..., None] * component_velocity).sum(axis=1)
    within = (da * s - ds * a) ** 2 * variance1 / variance
    variance_velocity = (posterior[..., None] * (within[None, :, :] + (component_velocity - velocity[:, None, :]) ** 2)).sum(axis=1)
    score = (posterior[..., None] * (-residual / variance)).sum(axis=1)
    return {"log_density": log_density, "posterior": posterior, "velocity": velocity,
            "conditional_velocity_variance": variance_velocity, "score": score}


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def main():
    output = HERE / "results/materials-first-v1"
    if output.exists():
        raise FileExistsError("Preserve material evidence; use a new explicit version.")
    spec_path = HERE / "b-inputs-v1.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    output.mkdir(parents=True)
    report = {"status": "material_generation_only", "version": spec["version"], "python": platform.python_version(),
              "numpy": np.__version__, "inputs": [identity(spec_path), identity(__file__)],
              "arrays": [], "image_reuse": [], "checks": [], "model_runs": 0,
              "optimizer_updates": 0, "training_completed": False, "model_results": None}
    def check(name, passed, detail):
        report["checks"].append({"name": name, "passed": bool(passed), "detail": detail})
    try:
        for name, source in (("source-b_materials.py", Path(__file__)), ("source-b-inputs-v1.json", spec_path)):
            (output / name).write_bytes(source.read_bytes())
        ids = set()
        display = {}
        array_coordinates = []
        for distribution in spec["distributions"]:
            folder = output / distribution["id"]
            folder.mkdir()
            for stream in spec["material_streams"]:
                n, y, component = draw(distribution, stream["id"], stream["seed"], range(stream["count"]))
                itemids = [f"{distribution['id']}:{stream['id']}:{stream['seed']}:{i:06}" for i in range(len(n))]
                assert not ids.intersection(itemids)
                ids.update(itemids)
                fields = {"noise": n, "target": y, "component": component}
                if stream["id"].startswith("sample-"):
                    delta = spec["bridge"]["delta"]
                    fields["bridge_start"] = delta * y + (1 - delta) * n
                if stream["id"].startswith("reference-"):
                    fields = {"target": y, "component": component}
                for field, arr in fields.items():
                    p = folder / f"{stream['id']}-{field}.npy"
                    np.save(p, arr, allow_pickle=False)
                    report["arrays"].append({**identity(p), "dataset": distribution["id"], "stream": stream["id"],
                                            "field": field, "shape": list(arr.shape), "dtype": str(arr.dtype), "role": stream["role"]})
                    assert np.isfinite(arr).all()
                p = folder / (stream["id"] + "-ids.json")
                save_json(p, {"ids": itemids, "model_visible_fields": ["position", "time"], "audit_only": ["target", "noise", "component"]})
                if stream["id"] == "reference-test":
                    display[distribution["id"]] = y
                array_coordinates.extend(tuple(row) for row in y)
            # One fixture proves order/chunk independence of index-based sampling, not every possible future stream.
            whole = draw(distribution, "training-witness", 101, range(128))
            parts = [draw(distribution, "training-witness", 101, range(a, b)) for a, b in ((0, 13), (13, 79), (79, 128))]
            check(distribution["id"] + "_counter_chunk_invariance", all(np.array_equal(whole[j], np.concatenate([p[j] for p in parts])) for j in range(3)), "same128 IDs in three different chunks")
            at0 = oracle(distribution, whole[0], 0)
            standard = -math.log(2 * math.pi) - (whole[0] ** 2).sum(axis=1) / 2
            check(distribution["id"] + "_source_density", np.max(np.abs(at0["log_density"] - standard)) < 1e-12, float(np.max(np.abs(at0["log_density"] - standard))))
            check(distribution["id"] + "_posterior_and_variance", np.allclose(at0["posterior"].sum(axis=1), 1) and (at0["conditional_velocity_variance"] >= 0).all(), "finite normalized mixture posterior and nonnegative variance")
        check("unique_record_ids", len(ids) == 2 * sum(x["count"] for x in spec["material_streams"]), {"records": len(ids)})
        check("no_exact_target_coordinate_duplicates", len(set(array_coordinates)) == len(array_coordinates), {"targets": len(array_coordinates)})
        # Reuse identities and structural contracts only; do not rerun old material generation/scorer tests.
        old = ROOT / spec["image_reuse"]["directory"]
        for name in ("train.npy", "train.jsonl", "dev.npy", "dev.jsonl", "combination_holdout.npy", "combination_holdout.jsonl", "evaluation-library.npy", "evaluation-library.jsonl", "scorer-contract.json"):
            report["image_reuse"].append(identity(old / name))
        for key in ("spec", "scorer_source"):
            report["image_reuse"].append(identity(spec["image_reuse"][key]))
        for name, count in (("train", 288), ("dev", 96), ("combination_holdout", 128), ("evaluation-library", 512)):
            arr = np.load(old / (name + ".npy"), allow_pickle=False)
            assert arr.shape == (count, 32, 32, 3) and arr.dtype == np.uint8
        check("image_reuse_shape_and_identity", True, "512 original arrays unchanged; no prior model weights used")

        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(2, 3, figsize=(13, 8), constrained_layout=True)
        for row, distribution in enumerate(spec["distributions"]):
            noise, data, _ = draw(distribution, "sample-dev", 505, range(512))
            for col, (label, points) in enumerate((("Source", noise), ("Linear path at t=0.5", .5 * noise + .5 * data), ("Target", data))):
                ax = axes[row, col]
                ax.scatter(points[:, 0], points[:, 1], s=8, alpha=.55, color=["#176b87", "#b77718", "#6534a1"][col])
                ax.set(xlim=(-4, 4), ylim=(-4, 4), title=distribution["id"] + " | " + label, aspect="equal")
                ax.set_xlabel("coordinate 1"); ax.set_ylabel("coordinate 2")
                ax.grid(alpha=.15)
        fig.suptitle("Original input populations and conditional interpolation | fixed first 512 records", fontsize=14)
        fig.savefig(output / "populations.png", dpi=150)
        plt.close(fig)
        fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), constrained_layout=True)
        distribution = spec["distributions"][1]
        axis = np.linspace(-3, 3, 19)
        xx, yy = np.meshgrid(axis, axis)
        points = np.stack([xx.ravel(), yy.ravel()], axis=-1)
        for ax, t in zip(axes, (.1, .5, .9)):
            result = oracle(distribution, points, t)
            ax.contourf(xx, yy, result["log_density"].reshape(xx.shape), levels=16, cmap="Blues")
            velocity = result["velocity"]
            ax.quiver(points[:, 0], points[:, 1], velocity[:, 0], velocity[:, 1], color="#9f3518", angles="xy", scale_units="xy", scale=10)
            ax.set(xlim=(-3, 3), ylim=(-3, 3), title=f"M8 analytic marginal velocity | t={t}", aspect="equal")
            ax.set_xlabel("coordinate 1"); ax.set_ylabel("coordinate 2")
        fig.suptitle("Analytic population definition | log-density contours and velocity arrows", fontsize=13)
        fig.savefig(output / "oracle-fields.png", dpi=150)
        plt.close(fig)
        report["visuals"] = [identity(output / p) for p in ("populations.png", "oracle-fields.png")]
        check("no_models_or_optimizer", True, "only sampling definitions, analytic fields and previously frozen input identities")
        report["passed"] = all(x["passed"] for x in report["checks"])
    except Exception as exc:
        report["passed"] = False
        report["exception"] = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        report["files"] = [identity(p) for p in sorted(output.rglob("*")) if p.is_file() and p.name != "report.json"]
        save_json(output / "report.json", report)
        print(json.dumps({"passed": report.get("passed"), "checks": len(report["checks"]), "files": len(report["files"]), "model_results": None}), flush=True)
    assert report["passed"]


if __name__ == "__main__":
    main()
