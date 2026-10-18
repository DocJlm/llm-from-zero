"""Original finite algebra checks; no upstream imports, models or training."""
from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
import itertools
import json
import math
from pathlib import Path
import platform

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "labs/111-flow-matching/results/a-paths-reflow-v1.json"
CASES = []


def identity(path):
    p = ROOT / path
    b = p.read_bytes()
    return {"path": path, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def record(name, evidence, passed):
    CASES.append({"name": name, "passed": bool(passed), "evidence": evidence})


def affine(a, x, b, y):
    assert len(x) == len(y)
    return [a * u + b * v for u, v in zip(x, y)]


def err(x, y):
    return max(abs(a - b) for a, b in zip(x, y))


def norm2(x):
    return sum(a * a for a in x)


def mse(x, y):
    return norm2(affine(1, x, -1, y)) / len(x)


def schedule(kind, t):
    if kind == "linear":
        return t, 1 - t, 1.0, -1.0
    if kind == "polynomial2":
        return t * t, 1 - t * t, 2 * t, -2 * t
    if kind == "cosine":
        a, s = math.sin(math.pi * t / 2), math.cos(math.pi * t / 2)
        return a, s, math.pi * s / 2, -math.pi * a / 2
    if kind == "vp_reverse_clock":
        # Integral beta from data-time 0 to r=1-t; beta(r)=0.1+19.9*r.
        r = 1 - t
        a = math.exp(-0.5 * (0.1 * r + 0.5 * 19.9 * r * r))
        s = math.sqrt(1 - a * a)
        da = 0.5 * (0.1 + 19.9 * r) * a
        return a, s, da, -a * da / s
    raise ValueError(kind)


def velocity_from_source(x, source, a, s, da, ds):
    if abs(a) < 1e-14:
        raise ValueError("source-to-velocity formula requires nonzero alpha")
    delta = da * s - ds * a
    return affine(da / a, x, -delta / a, source)


def velocity_from_target(x, target, a, s, da, ds):
    if abs(s) < 1e-14:
        raise ValueError("target-to-velocity formula requires nonzero sigma")
    delta = da * s - ds * a
    return affine(ds / s, x, delta / s, target)


def endpoints_from_velocity(x, velocity, a, s, da, ds):
    delta = da * s - ds * a
    if abs(delta) < 1e-14:
        raise ValueError("singular path/derivative matrix")
    return (affine(da / delta, x, -a / delta, velocity),
            affine(-ds / delta, x, s / delta, velocity))


def simpson(f, n=4096):
    assert n > 0 and n % 2 == 0
    return (f(0) + f(1) + sum((4 if i % 2 else 2) * f(i / n)
                              for i in range(1, n))) / (3 * n)


def constant_assignments(path):
    # Parse literal assignments only; never import the author's CUDA/LPIPS code.
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            try:
                value = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                continue
            for target in node.targets:
                out[ast.unparse(target)] = value
    return out


def main():
    if OUT.exists():
        raise FileExistsError(f"Preserve saved report: {OUT}")
    manifests = ["research/manifests/multimodal-flow-rf-guide-v1.json",
                 "research/manifests/multimodal-flow-rf-code-v1.json"]
    inputs = []
    for path in manifests:
        data = json.loads((ROOT / path).read_text(encoding="utf-8"))
        inputs.append(identity(path))
        for item in data["files"]:
            actual = identity(item["path"])
            assert all(actual[k] == item[k] for k in ("bytes", "sha256"))
            inputs.append(actual)

    x0, x1 = [2, -1, 0, 3], [0, 3, 2, -1]
    rows = []
    for kind in ("linear", "polynomial2", "cosine", "vp_reverse_clock"):
        for t in (0.1, 0.25, 0.5, 0.9):
            a, s, da, ds = schedule(kind, t)
            x, v = affine(a, x1, s, x0), affine(da, x1, ds, x0)
            e, d = endpoints_from_velocity(x, v, a, s, da, ds)
            residual = max(err(e, x0), err(d, x1),
                           err(velocity_from_source(x, x0, a, s, da, ds), v),
                           err(velocity_from_target(x, x1, a, s, da, ds), v))
            rows.append({"schedule": kind, "t": t, "max_error": residual})
    record("four_parameterizations_same_path", rows, max(r["max_error"] for r in rows) < 1e-11)

    a, s, da, ds = schedule("linear", 0.25)
    x, v, error = affine(a, x1, s, x0), affine(1, x1, -1, x0), [0.1, -0.2, 0.3, -0.4]
    ehat, dhat = affine(1, x0, 1, error), affine(1, x1, 1, error)
    ev = mse(velocity_from_source(x, ehat, a, s, da, ds), v)
    dv = mse(velocity_from_target(x, dhat, a, s, da, ds), v)
    raw = norm2(error) / 4
    record("loss_weights_change_with_parameterization", {
        "raw_output_mse": raw, "noise_derived_velocity_mse": ev,
        "data_derived_velocity_mse": dv, "velocity_weights": [16, 16 / 9]},
        abs(ev - 16 * raw) < 1e-13 and abs(dv - 16 / 9 * raw) < 1e-13)

    rejected = []
    for name, fn in [
        ("noise_at_t0", lambda: velocity_from_source(x0, x0, *schedule("linear", 0))),
        ("data_at_t1", lambda: velocity_from_target(x1, x1, *schedule("linear", 1))),
        ("zero_determinant", lambda: endpoints_from_velocity(x, v, 1, 1, 0, 0)),
    ]:
        try:
            fn()
        except ValueError:
            rejected.append(name)
    record("singular_conversions_rejected", rejected, len(rejected) == 3)

    # Independent N(0,I) -> N(m,I); posterior means computed analytically.
    t, m, point = 0.25, [2, -1], [1.5, 0.5]
    a, s, da, ds = schedule("linear", t)
    variance = a * a + s * s
    centered = affine(1, point, -a, m)
    score = [-u / variance for u in centered]
    epost = [s * u / variance for u in centered]
    vp = affine(1, m, (2 * t - 1) / variance, centered)
    vs = affine(da / a, point, s * (da * s - ds * a) / a, score)
    conditional_score = [-(u - a * z) / (s * s) for u, z in zip(point, m)]
    record("gaussian_score_is_posterior_noise_mean", {
        "point": point, "marginal_score": score, "posterior_noise": epost,
        "conditional_score_at_fixed_data_m": conditional_score,
        "velocity_from_conditional_mean": vp, "velocity_from_score": vs},
        err(score, [-u / s for u in epost]) < 1e-13 and err(vp, vs) < 1e-13
        and err(score, conditional_score) > 0.1)

    rows = []
    h = 1e-6
    for kind in ("linear", "polynomial2", "cosine", "vp_reverse_clock"):
        for t in (0.1, 0.25, 0.5, 0.9):
            a, s, da, ds = schedule(kind, t)
            lo, hi = schedule(kind, t - h), schedule(kind, t + h)
            residual = max(abs((hi[0] - lo[0]) / (2 * h) - da),
                           abs((hi[1] - lo[1]) / (2 * h) - ds))
            rows.append({"schedule": kind, "t": t, "derivative_error": residual})
    record("schedule_derivatives_and_finite_vp_endpoint", {
        "derivatives": rows, "vp_alpha_at_noise_end": schedule("vp_reverse_clock", 0)[0],
        "vp_source_exactly_standard_noise": False},
        max(r["derivative_error"] for r in rows) < 1e-8
        and schedule("vp_reverse_clock", 0)[0] > 0)

    target_mass, sampled_mass, losses = [0.5, 0.5], [0.75, 0.25], [1, 9]
    reference = sum(p * l for p, l in zip(target_mass, losses))
    changed = sum(q * l for q, l in zip(sampled_mass, losses))
    corrected = sum(q * (p / q) * l for p, q, l in zip(target_mass, sampled_mass, losses))
    record("time_density_and_importance_weight", {
        "target_mass": target_mass, "sampled_mass": sampled_mass, "bin_losses": losses,
        "uniform_expected_loss": reference, "uncorrected_expected_loss": changed,
        "importance_corrected_loss": corrected}, reference == corrected == 5 and changed == 3)

    rows = []
    for r in (0.0, 0.1, 0.25, 0.5, 0.9, 1.0):
        aa, ss, daa, dss = schedule("cosine", r)
        scale, dscale = aa + ss, daa + dss
        old_t = aa / scale
        dt = math.pi / 2 / (scale * scale)
        new_x = affine(aa, x1, ss, x0)
        old_x = affine(old_t, x1, 1 - old_t, x0)
        transformed = affine(dscale / scale, new_x, scale * dt, affine(1, x1, -1, x0))
        direct = affine(daa, x1, dss, x0)
        rows.append({"r": r, "old_t": old_t, "scale": scale,
                     "position_error": err(new_x, [scale * z for z in old_x]),
                     "velocity_error": err(transformed, direct)})
    record("scale_time_linear_to_cosine", rows,
           max(max(r["position_error"], r["velocity_error"]) for r in rows) < 1e-13)

    # x(t)=t^2, y(r)=x(1-r); a pointwise check catches an omitted time reversal.
    r = 0.25
    correct, wrong = -2 * (1 - r), -2 * r
    finite_difference = (((1 - r - h) ** 2) - ((1 - r + h) ** 2)) / (2 * h)
    record("reverse_clock_requires_old_time_one_minus_r", {
        "r": r, "analytic_derivative": correct, "wrong_same_clock_derivative": wrong,
        "finite_difference": finite_difference}, abs(correct - finite_difference) < 1e-9 and wrong != correct)

    v_cond = simpson(lambda t: 2 / ((1 - t) ** 2 + t * t))
    s_path = simpson(lambda t: 2 * (2 * t - 1) ** 2 / ((1 - t) ** 2 + t * t))
    record("gaussian_squared_cost_drop_equals_S_plus_V", {
        "dimension": 2, "simpson_panels": 4096, "original_cost": 9, "flow_endpoint_cost": 5,
        "conditional_variance_V": v_cond, "analytic_V_pi": math.pi,
        "straightness_S": s_path, "analytic_S_4_minus_pi": 4 - math.pi,
        "energy_identity_residual": 9 - 5 - v_cond - s_path},
        abs(v_cond - math.pi) < 1e-11 and abs(s_path - (4 - math.pi)) < 1e-11
        and abs(4 - v_cond - s_path) < 1e-11)

    z0, m = [1, 1], [2, -1]
    teacher_endpoint = affine(1, z0, 1, m)
    original_one_step = m.copy()
    reflow_one_step = affine(1, z0, 1, m)
    new_path = [affine(1, z0, t, m) for t in (0, 0.25, 0.5, 0.75, 1)]
    record("analytic_reflow_replaces_coupling", {
        "source": z0, "accurate_teacher_endpoint": teacher_endpoint,
        "original_velocity_one_step_endpoint": original_one_step,
        "new_constant_velocity": m, "new_path": new_path, "new_one_step_endpoint": reflow_one_step,
        "new_S": 0, "new_V": 0, "trained_network": False},
        reflow_one_step == teacher_endpoint == [3, 0] and original_one_step != teacher_endpoint)

    # R rotates by +90 degrees; A_t=(1-t)I+tR never becomes singular.
    rotation_rows = []
    for z in ([1, 2], [-2, 0.5], [0, 0]):
        rz = [-z[1], z[0]]
        true_v = affine(1, rz, -1, z)
        for t in (0, 0.25, 0.5, 0.75, 1):
            a, b = 1 - t, t
            det = a * a + b * b
            xt = affine(a, z, b, rz)
            recovered = [(a * xt[0] + b * xt[1]) / det,
                         (-b * xt[0] + a * xt[1]) / det]
            vx = [-recovered[1] - recovered[0], recovered[0] - recovered[1]]
            rotation_rows.append({"t": t, "determinant": det,
                                  "velocity_error": err(vx, true_v),
                                  "one_step_error": err(affine(1, z, 1, vx), rz)})
    # E||BX||^2=||B||_F^2 for X~N(0,I); no sampled estimate is used.
    rotation_cost, identity_cost = 4, 0
    record("straight_fixed_point_need_not_be_global_OT", {
        "source_and_target": "N(0,I_2)", "map": "R90", "rows": rotation_rows,
        "analytic_squared_cost": rotation_cost, "identity_map_squared_cost": identity_cost,
        "S": 0, "V": 0, "empirical_samples": 0},
        all(r["determinant"] > 0 and r["velocity_error"] < 1e-13 and r["one_step_error"] < 1e-13
            for r in rotation_rows) and rotation_cost > identity_cost)

    sources, targets = [-2, 0, 3], [4, -1, 1]
    alternatives = []
    for perm in itertools.permutations(range(3)):
        cost = sum((sources[i] - targets[j]) ** 2 for i, j in enumerate(perm)) / 3
        alternatives.append({"permutation": list(perm), "mean_squared_cost": cost})
    best = min(alternatives, key=lambda r: r["mean_squared_cost"])
    record("finite_batch_assignment_preserves_multisets", {
        "source": sources, "target": targets, "all_six_assignments": alternatives, "best": best,
        "global_population_OT_claimed": False}, best["permutation"] == [1, 2, 0]
        and best["mean_squared_cost"] == 1
        and sorted(targets[j] for j in best["permutation"]) == sorted(targets))

    bias = [0.2, -0.1]
    biased_m = affine(1, m, 1, bias)
    biased_endpoint = affine(1, z0, 1, biased_m)
    record("teacher_bias_survives_perfect_reflow", {
        "true_target_mean": m, "teacher_mean": biased_m, "reflow_mean": biased_m,
        "source": z0, "reflow_endpoint": biased_endpoint, "mean_error_squared": norm2(bias),
        "straightness_S": 0, "target_distribution_recovered": False},
        err(affine(1, biased_endpoint, -1, teacher_endpoint), bias) < 1e-13 and norm2(bias) > 0)

    prefix = ".references/multimodal-flow/rf-guide-v1/rf-repo/ImageGeneration/"
    default = constant_assignments(prefix + "configs/default_cifar10_configs.py")
    generate = constant_assignments(prefix + "configs/rectified_flow/cifar10_rf_gaussian_reflow_generate_data.py")
    training = constant_assignments(prefix + "configs/rectified_flow/cifar10_rf_gaussian_reflow_train.py")
    batch, requested = default["config.training.batch_size"], generate["reflow.total_number_of_samples"]
    actual, demo_requested = (requested // batch) * batch, 100000
    iterations = default["training.n_iters"]
    grid = [0.001 + i / 20 * 0.999 for i in range(20)]
    record("author_config_arithmetic_only_not_runtime", {
        "batch": batch, "configured_requested_pairs": requested, "whole_batches_pairs": actual,
        "README_request": demo_requested, "README_whole_batches_pairs": demo_requested // batch * batch,
        "n_iters_inherited": iterations, "fresh_range_zero_through_n_iters_updates": iterations + 1,
        "reflow_ema_rate": training["model.ema_rate"],
        "online_teacher_steps": 20, "euler_evaluation_grid": grid,
        "euler_total_dt": 20 * (1 / 20), "RK45_interval_length": 0.999,
        "constant_unit_velocity_endpoint_difference": 0.001,
        "upstream_executed": False, "seed_propagation_not_verified": True},
        batch == 128 and actual == 9984 and demo_requested // batch * batch == 99968
        and iterations + 1 == 1300002 and training["model.ema_rate"] == 0.9999)

    report = {"created_at": datetime.now(timezone.utc).isoformat(),
              "scope": "finite standard-library algebra and source-config arithmetic; not model evaluation",
              "python": platform.python_version(), "script": identity("labs/111-flow-matching/a_paths_reflow.py"),
              "inputs": inputs, "cases": CASES, "passed": sum(c["passed"] for c in CASES),
              "total": len(CASES), "model_runs": 0, "optimizer_steps": 0,
              "GPU_used": False, "network_calls": 0, "upstream_code_executed": False}
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"report": OUT.relative_to(ROOT).as_posix(), "passed": report["passed"], "total": report["total"]}))
    assert all(c["passed"] for c in CASES), "Inspect saved failures; do not overwrite this report."


if __name__ == "__main__":
    main()
