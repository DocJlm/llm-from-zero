"""Verify frozen C identities, dependencies and planned accounting, not runtime readiness."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))


def ident(path):
    raw = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    output = HERE / "results/c-design-check-v1.json"
    if output.exists():
        raise FileExistsError("Preserve first C check evidence.")
    sources = read("labs/111-flow-matching/c-sources-v1.json")
    plan = read("labs/111-flow-matching/c-plan-v1.json")
    contract = read("labs/111-flow-matching/c-contract-v1.json")
    report = {"checks": [], "scope": "source identity and complete C design only", "runtime_gates_passed": False,
              "model_runs": 0, "weights_downloaded": 0, "actual_scores": None,
              "inputs": [ident("labs/111-flow-matching/"+p) for p in ("C_SPEC_V1.md", "c-sources-v1.json", "c-prompts-v1.json", "c-plan-v1.json", "c-contract-v1.json", "c_verify_design.py")]}
    def check(name, value, detail):
        report["checks"].append({"name": name, "passed": bool(value), "detail": detail})
    try:
        records = sources["new_acquired_sources"]+sources["prior_source_bindings"]+sources["new_source_manifests"]+contract["bindings"]
        mismatch = [r["path"] for r in records if ident(r["path"]) != {k:r[k] for k in ("path", "bytes", "sha256")}]
        check("source_and_protocol_identities", not mismatch, {"records": len(records), "mismatches": mismatch})
        oldtree = read(".references/multimodal-flow/rf-guide-v1/rf-tree.json")
        tree = {r["path"]: r["sha"] for r in oldtree["tree"] if r["type"] == "blob"}
        mapped = []
        for p in (ROOT / ".references/multimodal-flow/c-sources-v1/rf").rglob("*.py"):
            name = "ImageGeneration/"+p.relative_to(ROOT / ".references/multimodal-flow/c-sources-v1/rf").as_posix()
            b = p.read_bytes(); sha = hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
            assert sha == tree[name]
            mapped.append(name)
        tree2 = {r["path"]:r["sha"] for r in read(".references/multimodal-flow/sd3-solvers-v1/sd3-tree.json")["tree"] if r["type"] == "blob"}
        b = (ROOT / ".references/multimodal-flow/c-sources-v1/sd3-ref/other_impls.py").read_bytes()
        assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest() == tree2["other_impls.py"]
        old_utils = ROOT / ".references/multimodal-flow/rf-guide-v1/rf-repo/ImageGeneration/utils.py"
        assert old_utils.read_bytes() == (ROOT / ".references/multimodal-flow/c-sources-v1/rf/utils.py").read_bytes()
        check("new_source_blobs_match_prior_fixed_commit_trees", True, {"RF_paths": mapped, "SD3": "other_impls.py", "duplicate_RF_utils_not_new_reading": True})
        wheel = ROOT / ".references/multimodal-flow/c-dependencies-v1/tensorflow_gan-2.0.0-py2.py3-none-any.whl"
        md = read(".references/multimodal-flow/c-dependencies-v1/tfgan-pypi.json")
        expected = next(x for x in md["urls"] if x["filename"] == wheel.name)["digests"]["sha256"]
        assert hashlib.sha256(wheel.read_bytes()).hexdigest() == expected
        with zipfile.ZipFile(wheel) as z:
            actual = (ROOT / ".references/multimodal-flow/c-dependencies-v1/tfgan/tensorflow_gan/python/eval/classifier_metrics.py").read_bytes()
            assert actual == z.read("tensorflow_gan/python/eval/classifier_metrics.py")
        check("metric_code_matches_published_wheel", True, {"version": "2.0.0", "installed_or_executed": False, "wheel_sha256": expected})
        jobs = plan["jobs"]; byid = {j["id"]: j for j in jobs}; done = set()
        while True:
            ready = {j["id"] for j in jobs if j["id"] not in done and set(j["dependencies"]) <= done}
            if not ready: break
            done |= ready
        check("unique_complete_dependency_graph", len(byid) == len(done) == len(jobs) == 175,
              {"resolved": len(done), "kinds": dict(Counter(j["kind"] for j in jobs))})
        check("no_invented_runtime_success", all(j["status"] == "not_started" and j["result"] is None and j["runtime_gates_passed"] is False and j["D_resource_binding"] is None for j in jobs)
              and contract["D_profile_binding"] is None and contract["runtime_gate_evidence"] is None,
              {"not_started": len(jobs), "C_model_results": None})
        for j in jobs:
            if j["kind"] == "gate": continue
            assert j["output_contract"] in contract["artifacts"]
            if j["kind"] in ("rf_diag", "rf_fine_reference", "rf_H_full", "rf_P_full"):
                assert j["dependencies"] == ["R-forward/"+j["checkpoint"]]
                nfe = j["nfe_per_path"]
                if nfe is None:
                    assert j["planned_model_batch_calls"] is None and j["planned_neural_branch_samples"] is None
                else:
                    assert j["planned_model_batch_calls"] == j["generated_paths"]//j["batch"]*nfe
                    assert j["planned_neural_branch_samples"] == j["generated_paths"]*nfe
            if j["kind"] == "rf_metrics":
                assert j["images"] == 50000 and "R-metric-runtime" in j["dependencies"]
        check("branch_dependencies_artifacts_and_adaptive_unknowns", True, "each RF generation uses its own checkpoint gate; metric assets do not gate generation; adaptive cost stays null")
        rpaths = 18*50176+15*50048+48*128+12*128+16
        fixed_calls = 9*49+3*391*(1+8+1+1)+12*(1+2+8)+16 + 16*(50+28+4+14+50+28+28+28+28+28)+112
        branches = 9*50176+3*50048*(1+8+1+1)+12*128*(1+2+8)+16*8 + 2*(16*(50+28+4+14+50+28+28+28+28+28)+112)
        check("independent_closed_form_planned_totals", rpaths == plan["summary"]["RF_generated_paths"] == 1661584
              and fixed_calls == plan["summary"]["fixed_NFE_model_batch_calls_subtotal"] == 18180
              and branches == plan["summary"]["fixed_NFE_neural_branch_samples_subtotal"] == 2129568,
              {"RF_paths": rpaths, "fixed_calls_only": fixed_calls, "fixed_branch_samples_only": branches, "full_adaptive_inclusive_total": None})
        check("SD3_equal_NFE_is_equal_branches_even_CFG1", byid["S-P0"]["nfe_per_image"] == byid["S-P8"]["nfe_per_image"] == 28
              and byid["S-P4"]["branches"] == 2 and byid["S-P4"]["planned_neural_branch_samples"] == 896,
              {"Euler28_calls_per16": byid["S-P0"]["planned_model_batch_calls"], "midpoint14_calls_per16": byid["S-P8"]["planned_model_batch_calls"], "CFG1_branch_samples": 896})
        # New midpoint stages, not an execution of the old A sampler tests.
        sigmas = [1., .7, .2, .001, 0.]
        stages = [v for a,b in zip(sigmas[:-1], sigmas[1:]) for v in (a, (a+b)/2)]
        check("midpoint_has_no_zero_sigma_division", min(stages) > 0 and len(stages) == 2*(len(sigmas)-1), {"stage_sigmas": stages, "model_calls": 0})
        prompt = read("labs/111-flow-matching/c-prompts-v1.json")
        check("prompt_rubrics_partial_tokenizer_credit_and_review_denominator", len(prompt["prompts"]) == 8 and all(p["actual_T5_ids"] is None and p["rubric"] for p in prompt["prompts"])
              and byid["S-review"]["planned_records"] == 320 and byid["S-review"]["actual_assignments"] is None,
              {"prompts": 8, "main_images": 160, "ratings": 320, "actually_assigned": 0, "T5_run_claimed": False})
        check("weight_metadata_does_not_claim_download", sum(a["bytes_published"] for a in sources["SD3_weights"]) == 15761034658
              and all(a["actual_download_sha256"] is None and a["downloaded"] is False for a in sources["SD3_weights"]),
              {"published_weight_bytes": 15761034658, "actual_downloaded_weight_bytes": 0, "license_acceptance": sources["SD3_license"]["accepted"]})
        report["passed"] = all(c["passed"] for c in report["checks"])
    except Exception as exc:
        report["passed"] = False; report["exception"] = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8", newline="\n")
        print(json.dumps({"passed": report.get("passed"), "checks": len(report["checks"]), "plan_jobs": 175, "model_results": None}))
    assert report["passed"]


if __name__ == "__main__":
    main()
