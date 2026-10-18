"""Freeze C author-source/asset metadata and complete reproduction job graph. No model run."""
from pathlib import Path
import hashlib
import json
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RF = [("R1", "10aPF5KC30SjVwr6rOnNosStpSGXnELXn", 2.58), ("R2", "16_5l-rUo7vimsGfHziO23KrWWmd9vlPp", 3.36),
      ("R3", "12Mn5nfAwfz4Hcw7AifyhF2AZ4EtEXdu1", 3.96), ("D1", "15ravhpH39l8OcZmVx5NKaeO0Vwzcuxru", 6.18),
      ("D2", "1Tf2SxNuKEnLIOLPupSVM3XQFqUWgfq8M", 4.85), ("D3", "1V4vxb0tZZy8QuNpkCpO5Ion7vnjuVLhh", 5.21)]
RF_METHODS = [("euler1", 1), ("euler2", 2), ("euler8", 8), ("rk45_tol1e-5", None)]
SD3 = [("S-P0", "euler", 28, 5, 3, False), ("S-P1", "euler", 4, 5, 3, False),
       ("S-P2", "euler", 14, 5, 3, False), ("S-P3", "euler", 50, 5, 3, False),
       ("S-P4", "euler", 28, 1, 3, False), ("S-P5", "euler", 28, 7, 3, False),
       ("S-P6", "euler", 28, 5, 1, False), ("S-P7", "euler", 28, 5, 3, True),
       ("S-P8", "midpoint", 14, 5, 3, False)]


def ident(path):
    p = ROOT / path
    raw = p.read_bytes()
    return {"path": p.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))


def write(name, data):
    p = HERE / name
    assert not p.exists(), p
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8", newline="\n")


def main():
    assert not (HERE / "c-plan-v1.json").exists()
    meta = read(".references/multimodal-flow/c-sources-v1/sd3-model-api.json")
    selected = ["sd3_medium.safetensors", "text_encoders/clip_g.safetensors", "text_encoders/clip_l.safetensors", "text_encoders/t5xxl_fp16.safetensors"]
    assets = []
    for path in selected:
        item = next(x for x in meta["siblings"] if x["rfilename"] == path)
        assets.append({"id": path, "repo": meta["id"], "revision": meta["sha"], "bytes_published": item["size"],
                       "sha256_published": item["lfs"]["sha256"], "actual_download_sha256": None,
                       "downloaded": False, "tensor_schema_verified": False,
                       "url": f"https://huggingface.co/{meta['id']}/resolve/{meta['sha']}/{path}"})
    tokenizer_man = read("research/manifests/multimodal-flow-c-dependencies-v1.json")
    source_records = []
    for name in ("multimodal-flow-c-sources-v1.json", "multimodal-flow-c-dependencies-v1.json"):
        source_records.extend(read("research/manifests/"+name)["files"])
    source_records.append(read("research/manifests/multimodal-flow-c-runlib-v1.json"))
    # Reuse prior complete source identities, excluding PDF derivatives and not claiming new reading.
    old_files = [".references/multimodal-flow/rf-guide-v1/rf-repo/README.md",
                 ".references/multimodal-flow/rf-guide-v1/rf-repo/ImageGeneration/sampling.py",
                 ".references/multimodal-flow/rf-guide-v1/rf-repo/ImageGeneration/sde_lib.py",
                 ".references/multimodal-flow/rf-guide-v1/rf-repo/ImageGeneration/configs/default_cifar10_configs.py",
                 ".references/multimodal-flow/rf-guide-v1/rf-repo/ImageGeneration/configs/rectified_flow/cifar10_rf_gaussian_ddpmpp.py"]
    old_files += [".references/multimodal-flow/sd3-solvers-v1/sd3-ref/"+name for name in ("README.md", "requirements.txt", "sd3_infer.py", "sd3_impls.py", "mmdit.py")]
    sources = {"version": "lab111-C-v1", "RF_commit": "5a1fd4dd3ea7db764ce370a84ce35f9c8b15fde6",
               "SD3_code_commit": "883b836841679d8791a5e346c861dd914fbb618d", "SD3_weight_repo_revision": meta["sha"],
               "new_source_manifests": [ident("research/manifests/"+p) for p in ("multimodal-flow-c-sources-v1.json", "multimodal-flow-c-runlib-v1.json", "multimodal-flow-c-dependencies-v1.json")],
               "new_acquired_sources": [{k: x[k] for k in ("path", "bytes", "sha256", "url")} for x in source_records],
               "prior_source_bindings": [ident(p) for p in old_files],
               "RF_weights": [{"id": name, "url": f"https://drive.google.com/file/d/{fileid}/view?usp=sharing", "author_reported_FID": fid,
                               "historical_protocol_fully_verified": False, "downloaded": False, "actual_sha256": None, "bytes": None,
                               "published_weight_license_verified": False} for name, fileid, fid in RF],
               "RF_reference_features": {"url": "https://drive.google.com/file/d/14UB27-Spi8VjZYKST3ZcT8YVhAluiFWI/view?usp=sharing", "local_name": "cifar10_stats.npz",
                                         "expected_key": "pool_3", "actual_rows": None, "actual_sha256": None, "downloaded": False},
               "RF_inception": {"url": "https://tfhub.dev/tensorflow/tfgan/eval/inception/1", "actual_sha256": None, "downloaded": False,
                                "expected_outputs": ["pool_3", "logits"], "actual_feature_dimensions": None},
               "SD3_weights": assets, "SD3_total_published_weight_bytes": sum(a["bytes_published"] for a in assets),
               "SD3_license": {"api_label": meta["cardData"]["license_name"], "gated": meta["gated"], "accepted": False,
                               "fixed_LICENSE_md_fulltext_read": False, "public_card_visible_text_read": True,
                               "card_url": "https://huggingface.co/stabilityai/stable-diffusion-3-medium", "code_license_is_not_weight_license": True},
               "tokenizer_sources": tokenizer_man["models"], "source_texts_read_status": "see independent reading ledger, not acquisition manifests",
               "source_cache_committed": False, "weights_or_image_datasets_downloaded": 0}
    write("c-sources-v1.json", sources)

    interface = read("labs/111-flow-matching/results/c-interfaces-v1.json")
    rows = next(c["detail"] for c in interface["checks"] if c["name"] == "eight_control_prompts_fit_CLIP")
    rubrics = [["visible_cat", "photographic_style"], ["red_cube", "blue_sphere", "cube_left_of_sphere", "white_table"],
               ["blue_cube", "red_sphere", "cube_left_of_sphere", "white_table"], ["exactly_three_cups", "yellow_cups", "ceramic_appearance", "wooden_shelf"],
               ["small_chalkboard", "legible_exact_HELLO", "white_letters"], ["green_triangle", "purple_circle", "triangle_above_circle", "plain_paper"],
               ["glass_bottle", "white_ceramic_bowl", "bottle_behind_bowl"], ["lighthouse", "sea_beside_lighthouse", "watercolor_style"]]
    prompts = [{**row, "rubric": rubric, "actual_T5_ids": None, "actual_T5_verified": False} for row, rubric in zip(rows, rubrics)]
    write("c-prompts-v1.json", {"version": "lab111-C-prompts-v1", "prompts": prompts, "seeds": [101, 202], "slots": 16,
                               "slot_order": "prompt_id ascending, then seed101 and202", "negative_prompt": "", "rubric_values": ["satisfied", "not_satisfied", "cannot_judge"],
                               "CLIP_evidence": ident("labs/111-flow-matching/results/c-interfaces-v1.json"), "generated_images": None})
    jobs = []
    def add(identifier, kind, deps=(), **kw):
        jobs.append({"id": identifier, "kind": kind, "dependencies": list(deps), "status": "not_started", "result": None,
                     "runtime_gates_passed": False, "D_resource_binding": None, **kw})
    gate_rules = {
        "R-assets": "fixed source/protocol identities and published checkpoint routing; individual weights checked per R-load gate",
        "R-runtime": "isolated resolved historical environment, singleCUDA device, nonempty D resource profile and precision controls",
        "R-metric-assets": "TFHub actual content/hash/signatures and reference NPZ pool_3 schema/finite rowsM/hash/terms",
        "R-metric-runtime": "actual TF/JAX/TFGAN import, device agreement, 16-image feature batch-equivalence and metric fixtures",
        "S-assets": "access/terms plus four actual weight SHA/lengths and selected source/tokenizer identities",
        "S-runtime": "resolved target environment, CUDA FP16/MATH-SDPA, CPU textFP32 and D resources",
        "S-tokenizers": "offline CLIP/T5 per-word wrapper, exact77 tokens for all prompts/empty, fixed IDs, no silent truncation",
        "S-model-boundary": "full keys/shapes/finite coverage, actual model geometry, finite real forward/decode, condition cache and original/P first-step identity"}
    for gate in gate_rules:
        dep = ("R-metric-assets", "R-runtime") if gate == "R-metric-runtime" else (("S-assets", "S-runtime") if gate == "S-tokenizers" else (("S-tokenizers",) if gate == "S-model-boundary" else ()))
        add(gate, "gate", dep, rule=gate_rules[gate])
    for name, _, _ in RF:
        add(f"R-load/{name}", "gate", ["R-assets", "R-runtime"], rule="obtain this checkpoint under verified terms; strict model/EMA coverage, actual SHA/step, no random missing state", checkpoint=name)
        add(f"R-forward/{name}", "gate", [f"R-load/{name}"], rule="actual FP32 finite NCSNpp forward and original/P supplied-z first Euler step bitwise equality", checkpoint=name)
    def rf_sample(identifier, kind, checkpoint, method, nfe, seed, pool, generated, batch, evaluated=0, deps=None):
        add(identifier, kind, deps or [f"R-forward/{checkpoint}"], checkpoint=checkpoint, method=method, seed=seed, pool=pool,
            batch=batch, generated_paths=generated, evaluated_images=evaluated, nfe_per_path=nfe,
            planned_model_batch_calls=None if nfe is None else generated//batch*nfe,
            planned_neural_branch_samples=None if nfe is None else generated*nfe,
            numerical_reference_is_exact=False, output_contract="rf_sample")
    for checkpoint, _, _ in RF:
        for seed in (11, 22):
            group = []
            for method, nfe in RF_METHODS:
                jid = f"R-diag/{checkpoint}/s{seed}/{method}"
                rf_sample(jid, "rf_diag", checkpoint, method, nfe, seed, "diag", 128, 128)
                group.append(jid)
            ref = f"R-fine/{checkpoint}/s{seed}"
            rf_sample(ref, "rf_fine_reference", checkpoint, "rk45_tol1e-6", None, seed, "diag", 128, 128)
            add(f"R-compare/{checkpoint}/s{seed}", "rf_diag_compare", group+[ref], checkpoint=checkpoint, seed=seed,
                comparison="endpoint differences, not pure discretization error when Euler clock differs", max_relative_reference_threshold=1e-3,
                output_contract="rf_comparison")
        for seed in (42, 43, 44):
            method, nfe = ("rk45_tol1e-5", None) if checkpoint.startswith("R") else ("euler1", 1)
            jid = f"R-H/{checkpoint}/s{seed}"
            rf_sample(jid, "rf_H_full", checkpoint, method, nfe, seed, "H_global_CUDA", 50176, 1024, 50000)
            add(jid.replace("R-H/", "R-metric-H/"), "rf_metrics", [jid, "R-metric-runtime"], images=50000,
                input_order="actual original glob order recorded before trimming", metrics=["FID", "IS", "KID"], output_contract="rf_metrics")
    for checkpoint, method, nfe in (("R1", "euler1", 1), ("R1", "euler8", 8), ("R1", "rk45_tol1e-5", None), ("R2", "euler1", 1), ("D2", "euler1", 1)):
        for seed in (11, 22, 33):
            jid = f"R-P-full/{checkpoint}/{method}/s{seed}"
            rf_sample(jid, "rf_P_full", checkpoint, method, nfe, seed, "full", 50048, 128, 50000)
            add(jid.replace("R-P-full/", "R-metric-P/"), "rf_metrics", [jid, "R-metric-runtime"], images=50000,
                input_order="global_id ascending first50000", metrics=["FID", "IS", "KID", "KID-P-audit"], output_contract="rf_metrics")
    add("R-restore", "rf_restore", ["R-forward/R1"], checkpoint="R1", pool="restore", seed=11, batch=8,
        slots=8, trajectories_per_slot=2, generated_paths=16, method="euler8", split_after=3, nfe_per_path=8,
        planned_model_batch_calls=16, planned_neural_branch_samples=128, output_contract="restore")
    add("S-H", "sd3_H", ["S-model-boundary"], images=16, width=1024, height=1024, method="euler", steps=50,
        cfg=5, shift=3, nfe_per_image=50, batch=1, branches=2, planned_model_batch_calls=800,
        planned_neural_branch_samples=1600, vae_decode_images=16, text_encoder_calls_each=32, output_contract="sd3_sample")
    for name, method, steps, cfg, shift, zero_t5 in SD3:
        nfe = steps*(2 if method == "midpoint" else 1)
        add(name, "sd3_P", ["S-model-boundary"], images=16, width=1024, height=1024, method=method, steps=steps, cfg=cfg,
            shift=shift, zero_T5_hidden=zero_t5, nfe_per_image=nfe, batch=1, branches=2,
            planned_model_batch_calls=16*nfe, planned_neural_branch_samples=32*nfe, vae_decode_images=16,
            text_encoder_calls_each=0, condition_cache="S-model-boundary fixed eight prompts+empty", output_contract="sd3_sample")
    add("S-decode-audit", "sd3_decode_audit", ["S-H", "S-P0"], existing_rgb_images=32, new_model_calls=0, new_vae_decode_images=0,
        output_contract="decode_audit")
    add("S-restore", "sd3_restore", ["S-model-boundary"], protocol="S-P0", slots=2, trajectories_per_slot=2,
        images=4, width=1024, height=1024, steps=28, split_after=11, nfe_per_image=28, branches=2,
        planned_model_batch_calls=112, planned_neural_branch_samples=224, vae_decode_images=4, output_contract="restore")
    add("S-review", "sd3_manual_review", ["S-H"]+[x[0] for x in SD3], images=160, reviewers=2, planned_records=320,
        actual_assignments=None, denominator_includes_failures=True, output_contract="manual_review")
    rdeps = [j["id"] for j in jobs if j["id"].startswith("R")]
    sdeps = [j["id"] for j in jobs if j["id"].startswith("S")]
    add("aggregate/R", "aggregate", rdeps, output_contract="aggregate")
    add("aggregate/S", "aggregate", sdeps, output_contract="aggregate")
    add("aggregate/C", "aggregate", ["aggregate/R", "aggregate/S"], output_contract="aggregate")
    counts = dict(sorted(Counter(j["kind"] for j in jobs).items()))
    assert len(jobs) == 175 and counts["gate"] == 20
    rpaths = sum(j.get("generated_paths", 0) for j in jobs)
    assert rpaths == 1661584
    metrics_images = sum(j.get("images", 0) for j in jobs if j["kind"] == "rf_metrics")
    assert metrics_images == 1650000
    summary = {"jobs": len(jobs), "counts": counts, "RF_generated_paths": rpaths, "RF_metric_images": metrics_images,
               "SD3_main_images": 160, "SD3_restore_images": 4, "SD3_manual_records": 320,
               "fixed_NFE_model_batch_calls_subtotal": sum(j.get("planned_model_batch_calls") or 0 for j in jobs),
               "fixed_NFE_neural_branch_samples_subtotal": sum(j.get("planned_neural_branch_samples") or 0 for j in jobs),
               "adaptive_model_calls_total": None, "all_model_calls_total": None,
               "SD3_vae_decode_images": sum(j.get("vae_decode_images", 0) for j in jobs),
               "RF_uint8_bare_bytes_all_generated": rpaths*32*32*3,
               "SD3_uint8_bare_bytes_including_restore": 164*1024*1024*3,
               "actual_model_results": None, "executed_plan_jobs": 0}
    write("c-plan-v1.json", {"version": "lab111-C-v1", "jobs": jobs, "summary": summary,
                             "human_or_agent_assignment_authorized_by_this_file": False})
    write("c-contract-v1.json", {"version": "lab111-C-v1", "status": "complete_reproduction_design_not_executed",
        "bindings": [ident("labs/111-flow-matching/"+p) for p in ("C_SPEC_V1.md", "c-sources-v1.json", "c-prompts-v1.json", "c-plan-v1.json", "c_design.py", "results/c-interfaces-v1.json")],
        "D_profile_binding": None, "runtime_gate_evidence": None, "all_runtime_gates_passed": False,
        "gates": gate_rules, "source_only_check_not_gate_completion": True,
        "RF_metrics": {"primary": ["FID", "IS", "KID"], "reference_rows_M": None, "reference_feature_width": None,
                       "KID_max_block_size": 1024, "KID_kernel": "(dot/dimension+1)^3", "FID_internal_dtype": "FP64_then_input_dtype",
                       "IS": "one whole set, not ten split average", "failure_main_metrics": None},
        "SD3": {"prompts": 8, "seeds": [101, 202], "empty_negative_prompt": True, "always_two_CFG_branches": True,
                "precision": {"text": "CPU_FP32", "MMDiT_and_VAE": "CUDA_FP16_MATH_SDPA"},
                "latent_process_out": "z/1.5305+.0609 once", "quality": "fixed criterion manual records; no tiny-sample FID"},
        "restoration": {"same_environment": "bitwise final latent/state and quantized pixels", "cross_device": "D separately names tolerance/version"},
        "artifacts": {"gate": ["actual_source_asset_environment_hashes", "shape_and_key_coverage", "finite_outputs", "D_profile_identity", "failures"],
            "rf_sample": ["all_initial_noise", "slot_IDs", "all_final_float", "uint8", "RNG_and_clock", "actual_NFE", "attempt_manifest"],
            "rf_comparison": ["coarse_fine_identity", "per_point_differences", "reference_gate", "clock_difference_warning"],
            "rf_metrics": ["all_features", "selected_ID_order", "reference_M", "actual_model_hash", "dtype", "raw_scores", "warnings"],
            "sd3_sample": ["noise", "three_token_IDs", "condition_identity", "sigma_grid", "both_latent_representations", "raw_RGB", "uint8_PNG", "calls"],
            "decode_audit": ["float_and_PNG_identity", "quantization_equality"],
            "restore": ["uninterrupted", "atomic_interrupted_state", "resumed", "all_RNG", "exact_comparison"],
            "manual_review": ["anonymous_order", "independent_ratings", "visible_evidence", "disagreement", "full_denominators"],
            "aggregate": ["every_attempt_identity", "individual_seed_scores", "mean_sample_std", "paired_differences", "unknowns"]},
        "author_historical_runs_reproduced": False, "actual_model_results": None})
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
