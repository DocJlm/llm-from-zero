"""Freeze the complete B matrix and artifact contracts. Does not instantiate/train models."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SEEDS = [101, 202, 303]
VARIANTS = [
    ("F-v-uniform", "linear", "uniform", "independent", "velocity", "none", "full", "M64", 4000),
    ("F-v-logit", "linear", "logit_normal_0_1", "independent", "velocity", "none", "full", "M64", 4000),
    ("F-v-cosine", "cosine", "uniform", "independent", "velocity", "none", "full", "M64", 4000),
    ("F-v-assignment", "linear", "uniform", "global_batch64_assignment", "velocity", "none", "full", "M64", 4000),
    ("R-v", "linear", "uniform", "teacher_stage1_pool", "velocity", "none", "full", "M64", 4000),
    ("D-map", "linear", "t0", "teacher_stage2_pool", "displacement", "none", "one_step", "M64", 2000),
    ("P-v", "linear", "uniform_interior", "independent", "velocity", "none", "bridge", "M64", 4000),
    ("P-eps", "linear", "uniform_interior", "independent", "noise_residual", "none", "bridge", "M64", 4000),
    ("P-eps-weighted", "linear", "uniform_interior", "independent", "noise_residual", "inverse_t_squared", "bridge", "M64", 4000),
    ("P-data", "linear", "uniform_interior", "independent", "data_residual", "none", "bridge", "M64", 4000),
    ("P-data-weighted", "linear", "uniform_interior", "independent", "data_residual", "inverse_remaining_time_squared", "bridge", "M64", 4000),
    ("F-wide", "linear", "uniform", "independent", "velocity", "none", "full", "M128", 4000),
    ("F-wide-budget", "linear", "uniform", "independent", "velocity", "none", "full", "M128", 1075),
]
METHODS = [("euler", 1, 1)] + [(method, stages, budget) for budget in (4, 16, 64)
                              for method, stages in (("euler", 1), ("midpoint", 2), ("rk4_3_8", 4))]


def ident(p):
    p = Path(p)
    if not p.is_absolute():
        p = ROOT / p
    b = p.read_bytes()
    return {"path": p.relative_to(ROOT).as_posix(), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def write(name, data):
    p = HERE / name
    assert not p.exists(), p
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def mlp(width):
    sizes = [19, width, width, width, 2]
    variables = []
    macs = 0
    for i, (a, b) in enumerate(zip(sizes[:-1], sizes[1:])):
        macs += a * b
        for suffix, shape, init in (("weight", [b, a], "zero" if i == 3 else "xavier_flat"), ("bias", [b], "zero")):
            variables.append({"name": f"fc{i}.{suffix}", "shape": shape, "elements": math.prod(shape), "trainable": True, "init": init})
    return {"id": f"M{width}", "architecture": "three_hidden_SiLU_MLP", "input_features": 19,
            "hidden_widths": [width] * 3, "output_features": 2, "variables": variables,
            "trainable_parameters": sum(v["elements"] for v in variables), "fixed_state_values": 0,
            "principal_forward_macs_per_sample": macs, "runtime_verified": False}


def main():
    assert not (HERE / "b-plan-v1.json").exists()
    source = ROOT / "labs/110-diffusion-transformer/b-layout-v1.json"
    old = json.loads(source.read_text(encoding="utf-8"))
    image = next(m for m in old["models"] if m["id"] == "D64-L4-P4-PIX")
    models = [mlp(64), mlp(128), {"id": "PIX-D64L4P4", "architecture": "Lab110_D64-L4-P4-PIX",
              "source_layout": ident(source), "source_model_id": image["id"], "config": image["config"],
              **image["layout"], "continuous_time_input": "1000*t into unchanged256-dimensional time embedding",
              "output_meaning": "velocity, no variance head", "runtime_verified": False}]
    assert [(m["trainable_parameters"], m["principal_forward_macs_per_sample"]) for m in models] == [(9730, 9536), (35842, 35456), (334832, 15200256)]
    mac = {m["id"]: m["principal_forward_macs_per_sample"] for m in models}
    configs = []
    for dataset in ("G", "M8"):
        for variant, path, density, coupling, head, weight, interval, model, updates in VARIANTS:
            configs.append({"id": dataset + "/" + variant, "dataset": dataset, "variant": variant,
                            "path": path, "time_density": density, "coupling": coupling, "head": head,
                            "loss_weight": weight, "interval": interval, "model": model, "updates": updates,
                            "global_batch": 64, "oracle_velocity_applicable": coupling == "independent",
                            "warmstart": "teacher_final_EMA" if variant in ("R-v", "D-map") else None})
    for variant, path, density in (("I-v-uniform", "linear", "uniform"), ("I-v-logit", "linear", "logit_normal_0_1"), ("I-v-cosine", "cosine", "uniform")):
        configs.append({"id": "IMG/" + variant, "dataset": "IMG", "variant": variant, "path": path,
                        "time_density": density, "coupling": "independent", "head": "velocity", "loss_weight": "none",
                        "interval": "full", "model": "PIX-D64L4P4", "updates": 4000, "global_batch": 24,
                        "oracle_velocity_applicable": False, "warmstart": None})
    jobs = []
    def add(identifier, kind, dependencies=(), **details):
        jobs.append({"id": identifier, "kind": kind, "dependencies": list(dependencies), "status": "not_started",
                     "result": None, "runtime_gates_passed": False, **details})
    def train_id(dataset, variant, seed):
        return f"train/{dataset}/{variant}/s{seed}"
    for c in configs:
        for seed in SEEDS:
            dataset, variant = c["dataset"], c["variant"]
            tid = train_id(dataset, variant, seed)
            dependencies = []
            if variant in ("R-v", "D-map"):
                stage, teacher_variant = (1, "F-v-uniform") if variant == "R-v" else (2, "R-v")
                pairid = f"teacher-pairs/{dataset}/stage{stage}/s{seed}"
                teacher = train_id(dataset, teacher_variant, seed)
                add(pairid, "teacher_pairs", [teacher], dataset=dataset, seed=seed, teacher=teacher,
                    source_count=2560, training_pairs=2048, dev_pairs=512, batch=64,
                    coarse_steps=128, fine_steps=256, method="rk4_3_8", nfe_per_source=1536,
                    planned_network_calls=61440, planned_branch_samples=3932160,
                    principal_forward_macs=3932160 * mac["M64"], relative_convergence_threshold=1e-3,
                    output_contract="teacher_pairs")
                dependencies = [pairid]
            add(tid, "train", dependencies, config=c["id"], dataset=dataset, model=c["model"], seed=seed,
                updates=c["updates"], global_batch=c["global_batch"],
                training_cards=c["updates"] * c["global_batch"],
                principal_forward_macs=c["updates"] * c["global_batch"] * mac[c["model"]], output_contract="training")
            diag_count = 18432 if dataset == "IMG" else (9216 if variant == "R-v" else (1024 if variant == "D-map" else 23040))
            diag_batch = 32 if dataset == "IMG" else 64
            add(tid.replace("train/", "diagnose/", 1), "diagnose", [tid], config=c["id"], dataset=dataset,
                seed=seed, planned_branch_samples=diag_count, planned_network_calls=diag_count // diag_batch,
                principal_forward_macs=diag_count * mac[c["model"]], oracle_velocity_applicable=c["oracle_velocity_applicable"],
                output_contract="diagnostic")
            cfgs = [1, 3] if dataset == "IMG" else [None]
            for cfg in cfgs:
                suffix = f"/cfg{cfg}" if cfg is not None else ""
                source_count, batch = (1024, 32) if dataset == "IMG" else (5120, 64)
                branches = 2 if cfg == 3 else 1
                refid = tid.replace("train/", "reference/", 1) + suffix
                if variant != "D-map":
                    coarse, fine = (64, 128) if dataset == "IMG" else (128, 256)
                    ref_nfe = 4 * (coarse + fine)
                    add(refid, "reference", [tid], config=c["id"], dataset=dataset, seed=seed, cfg=cfg,
                        interval=c["interval"], source_count=source_count, batch=batch, branches=branches,
                        coarse_steps=coarse, fine_steps=fine, method="rk4_3_8", nfe_per_source=ref_nfe,
                        planned_network_calls=(source_count // batch) * ref_nfe,
                        planned_branch_samples=source_count * ref_nfe * branches,
                        principal_forward_macs=source_count * ref_nfe * branches * mac[c["model"]],
                        convergence_threshold=1e-3, convergence_metric="max_per_image_RMSE_normalized" if dataset == "IMG" else "max_relative_L2",
                        output_contract="reference")
                methods = [("direct_map", 1, 1)] if variant == "D-map" else METHODS
                for method, stages, budget in methods:
                    sid = tid.replace("train/", "sample-eval/", 1) + suffix + f"/{method}-nfe{budget}"
                    add(sid, "sample_evaluate", [tid] if variant == "D-map" else [tid, refid],
                        config=c["id"], dataset=dataset, seed=seed, cfg=cfg, interval=c["interval"],
                        method=method, steps=budget // stages, nfe_per_source=budget, source_count=source_count,
                        batch=batch, branches=branches, planned_network_calls=(source_count // batch) * budget,
                        planned_branch_samples=source_count * budget * branches,
                        principal_forward_macs=source_count * budget * branches * mac[c["model"]],
                        output_contract="image_sample" if dataset == "IMG" else "vector_sample")
    for dataset in ("G", "M8"):
        for path, interval in (("linear", "full"), ("cosine", "full"), ("linear", "bridge")):
            rid = f"oracle-reference/{dataset}/{path}/{interval}"
            add(rid, "oracle_reference", dataset=dataset, path=path, interval=interval, source_count=5120, batch=64,
                coarse_steps=128, fine_steps=256, method="rk4_3_8", nfe_per_source=1536,
                planned_analytic_calls=122880, planned_analytic_samples=7864320, planned_network_calls=0,
                principal_forward_macs=None, exact_gaussian_reference=dataset == "G", convergence_threshold=1e-3,
                exact_error_threshold=1e-4 if dataset == "G" else None, output_contract="oracle_reference")
            for method, stages, budget in METHODS:
                add(f"oracle-sample-eval/{dataset}/{path}/{interval}/{method}-nfe{budget}", "oracle_sample_evaluate", [rid],
                    dataset=dataset, path=path, interval=interval, method=method, steps=budget // stages,
                    nfe_per_source=budget, source_count=5120, batch=64,
                    planned_analytic_calls=80 * budget, planned_analytic_samples=5120 * budget,
                    planned_network_calls=0, principal_forward_macs=None, output_contract="vector_sample")
    add("aggregate/B-v1", "aggregate", [j["id"] for j in jobs], output_contract="aggregate")
    counts = {kind: sum(j["kind"] == kind for j in jobs) for kind in sorted({j["kind"] for j in jobs})}
    assert counts == {"aggregate": 1, "diagnose": 87, "oracle_reference": 6, "oracle_sample_evaluate": 60,
                      "reference": 90, "sample_evaluate": 906, "teacher_pairs": 12, "train": 87}, counts
    assert len(configs) == 29 and len(jobs) == 1249
    assert sum(j["updates"] for j in jobs if j["kind"] == "train") == 318450
    summary = {"configs": len(configs), "jobs": len(jobs), "counts": counts,
               "training_updates": 318450, "training_cards": sum(j["training_cards"] for j in jobs if j["kind"] == "train"),
               "planned_network_calls_by_kind": {kind: sum(j.get("planned_network_calls", 0) for j in jobs if j["kind"] == kind) for kind in counts},
               "planned_neural_branch_samples_by_kind": {kind: sum(j.get("planned_branch_samples", 0) for j in jobs if j["kind"] == kind) for kind in counts},
               "principal_forward_macs_by_kind": {kind: sum(j.get("principal_forward_macs") or 0 for j in jobs if j["kind"] == kind) for kind in counts},
               "proxy_exclusions": ["backward", "norm/activation/softmax", "analytic oracle work", "assignment", "metrics", "IO", "communication"],
               "executed_training_updates": 0, "model_results": None}
    bindings = [ident(HERE / "B_SPEC_V1.md"), ident(HERE / "b-inputs-v1.json"), ident(HERE / "b_materials.py"),
                ident(HERE / "results/materials-first-v1/report.json"), ident(source), ident("labs/110-diffusion-transformer/B_SPEC_V1.md")]
    contract = {
        "version": "lab111-B-v1", "status": "complete_algorithmic_design_not_executed", "bindings": bindings,
        "normalization": {"vector": "no normalization", "image": "uint8/127.5-1, NCHW"},
        "intervals": {"full": [0, 1], "bridge": [0.02, 0.98], "one_step": [0, 1]},
        "training": {"optimizer": "Adam", "lr": 0.0002, "betas": [0.9, 0.999], "eps": 1e-8, "weight_decay": 0,
                     "clip_l2": 1., "ema": 0.99, "precision_reference": "CPU_FP32", "checkpoint_selection": "final_EMA",
                     "initialization": "per_tensor_SHA_seed_and_explicit_rule", "warmstart_rule": "copy_teacher_EMA_reset_optimizer_step_EMA"},
        "diagnostics": {"full_times": [0, .05, .125, .25, .5, .75, .875, .95, 1],
                        "bridge_times": [.02, .05, .125, .25, .5, .75, .875, .95, .98],
                        "weights": ["raw", "EMA"], "image_conditions": ["given", "null"], "no_test_selection": True},
        "vector_metrics": {"sliced_w2_squared_directions": 64, "direction_angle": "pi*j/64", "mmd": "unbiased_squared",
                           "rbf_sigmas": [.1, .5, 1, 2], "accumulation": "FP64 blocked fixed order", "failure_primary_metric": None,
                           "other_metrics": ["mean_error_L2", "raw_second_moment_error_Frobenius", "mean_true_target_NLL", "M8_posterior_mass_TV"],
                           "bridge_reference": "reconstruct reference-stream noise with frozen counter, mix .98 data+.02 noise, save arrays and SHA at metric run"},
        "image_metrics": {"scorer_contract": ident("labs/110-diffusion-transformer/results/materials-first-v1/scorer-contract.json"),
                          "slots": 1024, "conditions": 32, "noise_slots_per_condition": 32, "no_clip_before_score": True,
                          "seen_target": "12 training modes uniform plus other bucket", "holdout_target": "16 legal modes uniform plus other bucket"},
        "common_runtime_gates": ["input_identity", "model_layout_and_initialization", "training_visibility", "loss_global_reduction",
                                 "bounded_forward_gradient", "checkpoint_restore", "D_execution_profile_resources"],
        "runtime_gate_evidence": None, "D_profile_binding": None,
        "artifact_fields": {
            "training": ["raw", "EMA", "Adam", "RNG", "counter_and_cursor", "checkpoints", "training_log", "manifest"],
            "teacher_pairs": ["source", "coarse_endpoint", "fine_endpoint", "point_error", "split_IDs", "teacher_identity", "calls", "manifest"],
            "diagnostic": ["per_record_metrics", "group_metrics", "failures", "input_hashes", "weight_hashes", "calls"],
            "reference": ["coarse", "fine", "convergence", "all_slot_IDs", "weight_identity", "calls", "manifest"],
            "oracle_reference": ["coarse", "fine", "exact_G_if_applicable", "convergence", "input_identity", "analytic_calls", "manifest"],
            "vector_sample": ["all_points", "slot_IDs", "finite_mask", "solver_errors", "reference_identity", "population_metrics", "calls", "manifest"],
            "image_sample": ["raw_float_normalized", "per_slot_RGB_metrics", "all_slot_IDs", "failures", "calls", "fixed_display_slots", "manifest"],
            "aggregate": ["all_attempt_identities", "seed_metrics", "paired_differences", "work_ledger", "limitations"]},
        "states": {"planned": "not_started", "missing_results": None, "successful_commit": "COMMITTED",
                   "failure": "retain attempt; do not silently skip samples or relax thresholds"},
        "actual_model_results": None}
    write("b-models-v1.json", {"version": "lab111-B-v1", "models": models, "runtime_verified": False})
    write("b-contract-v1.json", contract)
    write("b-plan-v1.json", {"version": "lab111-B-v1", "configs": configs, "seeds": SEEDS, "jobs": jobs, "summary": summary,
                              "scope": "design only; no training or evaluation runner executed"})
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
