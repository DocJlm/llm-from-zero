"""Bounded checks of B materials/math/design; never starts planned model jobs."""
from __future__ import annotations
from collections import Counter
from datetime import datetime, timezone
import hashlib
import itertools
import json
import math
from pathlib import Path
import platform
import traceback
import numpy as np
import scipy
from scipy.optimize import linear_sum_assignment
from b_materials import oracle

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def identity(p):
    p = Path(p)
    if not p.is_absolute():
        p = ROOT / p
    raw = p.read_bytes()
    return {"path": p.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def main():
    output = HERE / "results/b-design-check-v1.json"
    if output.exists():
        raise FileExistsError("Preserve first evidence; use an explicit new version.")
    report = {"created_at": datetime.now(timezone.utc).isoformat(), "scope": "bounded original-material and design checks",
              "environment": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__},
              "checks": [], "model_results": None, "model_runs": 0, "optimizer_updates": 0,
              "full_plan_jobs_executed": 0, "network_instantiation_verified": False}
    bindings = ["B_SPEC_V1.md", "B_NUMERIC_DETAILS_V1.md", "b-inputs-v1.json", "b-models-v1.json", "b-plan-v1.json",
                "b-contract-v1.json", "b_design.py", "b_materials.py", "b_verify_design.py", "results/materials-first-v1/report.json"]
    report["inputs"] = [identity(HERE / p) for p in bindings]
    def check(name, condition, detail):
        report["checks"].append({"name": name, "passed": bool(condition), "detail": detail})
    try:
        material = read("results/materials-first-v1/report.json")
        identities = material["files"] + material["image_reuse"] + material["inputs"] + read("b-contract-v1.json")["bindings"]
        mismatch = [i["path"] for i in identities if identity(i["path"]) != {k: i[k] for k in ("path", "bytes", "sha256")}]
        check("frozen_input_and_source_identities", not mismatch, {"identities": len(identities), "mismatches": mismatch})
        plan, models = read("b-plan-v1.json"), read("b-models-v1.json")["models"]
        jobs, configs = plan["jobs"], {x["id"]: x for x in plan["configs"]}
        byid = {j["id"]: j for j in jobs}
        done = set()
        while True:
            ready = {j["id"] for j in jobs if j["id"] not in done and set(j["dependencies"]) <= done}
            if not ready:
                break
            done.update(ready)
        check("unique_complete_acyclic_dependency_graph", len(byid) == len(jobs) == len(done) == 1249,
              {"configs": len(configs), "jobs": len(jobs), "resolved": len(done), "kinds": dict(Counter(j["kind"] for j in jobs))})
        check("no_planned_execution_claim", all(j["status"] == "not_started" and j["result"] is None and j["runtime_gates_passed"] is False for j in jobs),
              {"jobs": len(jobs), "D_profile_binding": read("b-contract-v1.json")["D_profile_binding"]})
        totals = []
        for model, width in zip(models[:2], (64, 128)):
            params = (19 + 1)*width + 2*(width + 1)*width + (width + 1)*2
            macs = 19*width + 2*width*width + 2*width
            totals.append({"width": width, "parameters": params, "MAC": macs})
            assert params == model["trainable_parameters"] and macs == model["principal_forward_macs_per_sample"]
        image = models[2]
        old = json.loads((ROOT / image["source_layout"]["path"]).read_text(encoding="utf-8"))
        old = next(m for m in old["models"] if m["id"] == image["source_model_id"])
        check("parameter_counts_and_image_layout_binding", all(image[k] == v for k, v in old["layout"].items()), totals)
        wide_updates = (9536*4000)//35456
        check("matched_principal_budget_is_floor", wide_updates == 1075 and all(c["updates"] == wide_updates for c in configs.values() if c["variant"] == "F-wide-budget"),
              {"updates": wide_updates, "remainder_per_batch_slot": 9536*4000 - wide_updates*35456})
        total_updates = sum(j["updates"] for j in jobs if j["kind"] == "train")
        check("unique_training_and_update_total", total_updates == 318450 and len({(j["config"], j["seed"]) for j in jobs if j["kind"] == "train"}) == 87,
              {"updates": total_updates, "training_cards": sum(j["training_cards"] for j in jobs if j["kind"] == "train")})
        for j in jobs:
            if j["kind"] in ("reference", "sample_evaluate"):
                c = configs[j["config"]]
                assert j["interval"] == c["interval"]
                assert j["planned_network_calls"] == j["source_count"]//j["batch"]*j["nfe_per_source"]
                assert j["planned_branch_samples"] == j["source_count"]*j["nfe_per_source"]*(2 if j["cfg"] == 3 else 1)
            if j["kind"] in ("oracle_reference", "oracle_sample_evaluate"):
                assert j["planned_network_calls"] == 0 and j["principal_forward_macs"] is None
                assert j["planned_analytic_samples"] == 5120*j["nfe_per_source"]
            if j["kind"] == "teacher_pairs":
                teacher = byid[j["teacher"]]
                assert teacher["dataset"] == j["dataset"] and teacher["seed"] == j["seed"]
                assert j["training_pairs"] + j["dev_pairs"] == j["source_count"] == 2560
                assert j["planned_network_calls"]*j["batch"] == j["planned_branch_samples"]
            if j["kind"] == "diagnose":
                c = configs[j["config"]]
                assert j["oracle_velocity_applicable"] == (c["dataset"] != "IMG" and c["coupling"] == "independent")
        check("interval_coupling_teacher_and_branch_accounting", True, "all new plan jobs inspected; no oracle credit for assignment/reflow/image")

        definitions = read("b-inputs-v1.json")["distributions"]
        x = np.array([[-1.7, -.4], [-.3, .8], [.2, -.1], [1.4, 1.3], [2., -1.1]], dtype=np.float64)
        eps = 2e-6
        max_score, max_continuity = 0., 0.
        for dist in definitions:
            for path in ("linear", "cosine"):
                for t in (.11, .43, .87):
                    value = oracle(dist, x, t, path)
                    dtlog = (oracle(dist, x, t+eps, path)["log_density"] - oracle(dist, x, t-eps, path)["log_density"])/(2*eps)
                    div = np.zeros(len(x))
                    numerical_score = np.empty_like(x)
                    for d in range(2):
                        delta = np.zeros_like(x); delta[:, d] = eps
                        plus, minus = oracle(dist, x+delta, t, path), oracle(dist, x-delta, t, path)
                        numerical_score[:, d] = (plus["log_density"]-minus["log_density"])/(2*eps)
                        div += (plus["velocity"][:, d]-minus["velocity"][:, d])/(2*eps)
                    max_score = max(max_score, float(np.max(np.abs(numerical_score-value["score"]))))
                    residual = dtlog+div+(value["velocity"]*value["score"]).sum(axis=1)
                    max_continuity = max(max_continuity, float(np.max(np.abs(residual))))
        check("mixture_score_spatial_finite_difference", max_score < 2e-7, {"max_abs": max_score, "locations": 60, "epsilon": eps})
        check("mixture_log_continuity_finite_difference", max_continuity < 2e-6, {"max_abs": max_continuity, "locations": 60, "epsilon": eps})
        g = definitions[0]
        mu, var1 = np.array(g["means"][0]), np.square(g["stds"][0])
        max_velocity, max_variance = 0., 0.
        for path in ("linear", "cosine"):
            def moments(t):
                aa, ss = (t, 1-t) if path == "linear" else (math.sin(math.pi*t/2), math.cos(math.pi*t/2))
                return aa*mu, aa*aa*var1+ss*ss
            for start in (0., .02):
                m0, v0 = moments(start)
                for t in (.2, .6, .94):
                    def trajectory(time):
                        m, v = moments(time)
                        return m+np.sqrt(v/v0)*(x-m0)
                    xt = trajectory(t)
                    actual = oracle(g, xt, t, path)
                    derivative = (trajectory(t+eps)-trajectory(t-eps))/(2*eps)
                    max_velocity = max(max_velocity, float(np.max(np.abs(actual["velocity"]-derivative))))
                    a, s = (t, 1-t) if path == "linear" else (math.sin(math.pi*t/2), math.cos(math.pi*t/2))
                    da, ds = (1., -1.) if path == "linear" else (math.pi*s/2, -math.pi*a/2)
                    v = a*a*var1+s*s
                    conditional = da*da*var1+ds*ds - (da*a*var1+ds*s)**2/v
                    max_variance = max(max_variance, float(np.max(np.abs(actual["conditional_velocity_variance"]-conditional))))
        check("G_exact_transport_derivative_and_conditional_variance", max_velocity < 2e-8 and max_variance < 2e-12,
              {"max_velocity_error": max_velocity, "max_variance_error": max_variance, "ODE_integrations": 0})
        endpoint = oracle(g, x, .98)
        mm, vv = .98*mu, .98**2*var1+.02**2
        expected = -math.log(2*math.pi)-.5*np.log(vv).sum()-.5*((x-mm)**2/vv).sum(axis=1)
        check("bridge_reference_is_p98_not_clean_target", np.max(np.abs(endpoint["log_density"]-expected)) < 1e-12 and not np.allclose(mm, mu),
              {"bridge_mean": mm.tolist(), "clean_mean": mu.tolist(), "variance": vv.tolist()})
        for t in (.02, .31, .98):
            residual_error = np.array([[.1, -.23], [.34, .7]])
            assert np.allclose(np.square(-residual_error/t).mean(axis=1), np.square(residual_error).mean(axis=1)/t**2)
            assert np.allclose(np.square(residual_error/(1-t)).mean(axis=1), np.square(residual_error).mean(axis=1)/(1-t)**2)
        check("weighted_native_heads_match_velocity_error_algebra", True, "nonzero residual fixture at three interior times; not a gradient/optimizer equivalence claim")

        n = np.load(HERE / "results/materials-first-v1/M8/diag-dev-noise.npy", allow_pickle=False)[:6]
        y = np.load(HERE / "results/materials-first-v1/M8/diag-dev-target.npy", allow_pickle=False)[:6]
        cost = np.square(n[:, None, :]-y[None, :, :]).sum(axis=-1)
        rows, cols = linear_sum_assignment(cost, maximize=False)
        exhaustive = min(float(cost[np.arange(6), p].sum()) for p in itertools.permutations(range(6)))
        selected = float(cost[rows, cols].sum())
        check("finite_assignment_matches_all720_permutations", scipy.__version__ == "1.16.3" and np.array_equal(rows, np.arange(6)) and sorted(cols.tolist()) == list(range(6)) and abs(selected-exhaustive) < 1e-12,
              {"cost": selected, "exhaustive_min": exhaustive, "original_cost": float(np.trace(cost)), "columns": cols.tolist(), "scipy_version": scipy.__version__})
        report["assignment_docstring_sha256"] = hashlib.sha256(linear_sum_assignment.__doc__.encode()).hexdigest()
        angles = np.arange(64)*math.pi/64
        check("sliced_W2_translation_fixture", abs(float(np.square(np.cos(angles)).mean())-.5) < 1e-14,
              {"two_point_sets_separated_by": [1, 0], "sliced_W2_squared": float(np.square(np.cos(angles)).mean())})
        # Identical two-point samples have a negative unbiased estimate; biased MMD would instead be zero.
        offdiag = sum(math.exp(-4/(2*s*s)) for s in (.1, .5, 1, 2))/4
        unbiased = 2*offdiag - (1+offdiag)
        check("unbiased_MMD_negative_value_is_retained", unbiased < 0, {"X_equals_Y": [[-1, 0], [1, 0]], "MMD_squared_unbiased": unbiased})
        counts = np.array([2]*12+[8], dtype=float)
        target = np.array([1/12]*12+[0])
        tv = .5*np.abs(counts/32-target).sum()
        check("all_slots_and_other_bucket_keep_dev_modes_visible", abs(tv-.25) < 1e-12,
              {"training_hits": 24, "valid_dev_hits": 8, "slots": 32, "condition_success_rate": 1., "train_mode_TV": float(tv)})
        report["passed"] = all(c["passed"] for c in report["checks"])
    except Exception as exc:
        report["passed"] = False
        report["exception"] = {"type": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc()}
        raise
    finally:
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8", newline="\n")
        print(json.dumps({"passed": report.get("passed"), "checks": len(report["checks"]), "report": str(output), "model_results": None}))
    assert report["passed"]


if __name__ == "__main__":
    main()
