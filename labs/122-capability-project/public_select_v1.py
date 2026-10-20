"""Select one development LR/step per method from all twelve complete trials."""
from pathlib import Path
import argparse
import copy
import json
import math
import platform
from task_v1 import require
from public_io_v1 import contracts, current_sources_match, verify_file, identity, write_json, digest_file
from public_protocol_v1 import ByteVocabulary
from public_evaluate_v1 import summarize

HERE = Path(__file__).resolve().parent


def metrics(validation):
    roles = validation["roles"]
    new, old = roles["new-validation"], roles["old-validation"]
    return {"new_macro": new["macro_accuracy"], "content_nll": new["content_mean_nll"],
            "old_lookup": old["by_category"]["lookup"]["accuracy"],
            "old_copy": old["by_category"]["copy"]["accuracy"],
            "unnecessary_refusal": new["unnecessary_refusal_rate"],
            "unsupported_answer": new["unsupported_answer_rate"]}


def choose(records, plan):
    """Pure selection arithmetic; callers must validate actual run artifacts first."""
    expected = {(m, lr, seed) for m in ["full", "lora"] for lr in plan[m+"_lrs"] for seed in plan["seeds"]}
    actual = [(r["identity"]["method"], r["identity"]["learning_rate"], r["identity"]["seed"]) for r in records]
    require(len(actual) == len(set(actual)) and set(actual) == expected, "complete twelve-trial grid required")
    indexed = {key: report for key, report in zip(actual, records)}
    base = metrics(next(v for v in records[0]["validation"] if v["step"] == 0))
    for report in records:
        require(report["status"] == "complete" and report["step"] == 150, "partial trial cannot enter selection")
        require([v["step"] for v in report["validation"]] == [0, 50, 100, 150], "complete development timeline")
        reference = metrics(report["validation"][0])
        require(all(math.isfinite(v) for v in reference.values()), "finite baseline")
        require(all(abs(reference[k]-base[k]) <= (1e-6 if k == "content_nll" else 1e-12) for k in base),
                "common base development result differs")
    candidates, selected = {}, {}
    for method in ["full", "lora"]:
        options = []
        for lr in plan[method+"_lrs"]:
            trials = [indexed[(method, lr, seed)] for seed in plan["seeds"]]
            for step in [0, 50, 100, 150]:
                values = [metrics(next(v for v in r["validation"] if v["step"] == step)) for r in trials]
                mean = {key: math.fsum(v[key] for v in values)/3 for key in base}
                require(all(math.isfinite(v) for v in mean.values()), "finite candidate metrics")
                guard = plan["selection"]
                passed = (base["old_lookup"]-mean["old_lookup"] <= guard["old_lookup_max_accuracy_drop"]+1e-12
                    and base["old_copy"]-mean["old_copy"] <= guard["old_copy_max_accuracy_drop"]+1e-12
                    and mean["unnecessary_refusal"] <= guard["new_answerable_max_unnecessary_refusal_rate"]+1e-12
                    and mean["unsupported_answer"] <= guard["new_unanswerable_max_unsupported_answer_rate"]+1e-12)
                options.append({"method": method, "learning_rate": lr, "step": step, "mean": mean,
                                "per_seed": dict(zip(map(str, plan["seeds"]), values)), "eligible": passed})
        eligible = [c for c in options if c["eligible"]]
        selected[method] = (min(eligible, key=lambda c: (-c["mean"]["new_macro"], c["mean"]["content_nll"],
                                                       c["step"], c["learning_rate"])) if eligible else None)
        candidates[method] = options
    return {"baseline": base, "candidates": candidates, "selected": selected,
            "scope": "development candidate selection, never deployment approval or confirmation-based tuning"}


def validate_run(path, decoder):
    path = Path(path).resolve()
    report = json.loads((path/"run.json").read_bytes())
    require(report["schema"] == "lab122-public-run-v1", "public run schema")
    trial = report["identity"]
    current_sources_match(trial["cohort"], require_runtime=False)
    require(report["status"] == "complete" and report["step"] == trial["planned_steps"] == 150, "complete study run")
    require(trial["train_rows"] == 800 and trial["observe_steps"] == [0, 50, 100, 150], "study budget")
    plan, _ = contracts()
    require(trial["optimizer"] == plan["optimizer"], "frozen optimizer")
    checkpoints = {entry["step"]: entry for entry in report["checkpoints"]}
    require(len(checkpoints) == len(report["checkpoints"]), "duplicate checkpoint step")
    require(all(step in checkpoints for step in [0, 50, 100, 150]), "development checkpoint coverage")
    for point in report["validation"]:
        evaluation_path = verify_file(point["report"])
        evaluation = json.loads(evaluation_path.read_bytes())
        require(evaluation["binding"] == {"identity": trial, "step": point["step"], "purpose": "development"},
                "development evaluation binding")
        require(evaluation["roles"] == point["roles"] and evaluation["attempts"] == 280, "development summary binding")
        require(evaluation["roles"]["new-validation"]["attempts"] == 200
                and evaluation["roles"]["old-validation"]["attempts"] == 80, "development denominators")
        reconstructed = {}
        for entry in evaluation["records"]:
            record_path = verify_file(entry)
            role = record_path.stem
            require(role in ["new-validation", "old-validation"] and role not in reconstructed, "development roles only")
            truth = {r["id"]: r for r in [json.loads(line) for line in
                (HERE/"results/public-foundations-v2/prepared"/(role+".jsonl")).read_bytes().splitlines()]}
            records = [json.loads(line) for line in record_path.read_bytes().splitlines()]
            require(len(records) == len(truth) and {r["id"] for r in records} == set(truth), "evaluation row coverage")
            for record in records:
                original = truth[record["id"]]
                require(all(record[k] == original[k] for k in ["parent_id", "task", "case", "split"]), "evaluation row identity")
                require(record["stop_reason"] in ["eos", "step_budget", "context_limit"], "stop reason")
                ids = record["sampled_ids"]
                require(len(ids) == len(record["trace"]) <= 64, "trace length")
                if record["stop_reason"] == "step_budget":
                    require(len(ids) == 64, "complete step budget")
                if record["stop_reason"] == "context_limit":
                    require(len(original["prompt_ids"])+len(ids) > 1024, "context stop")
                for i, step in enumerate(record["trace"]):
                    require(step["step"] == i+1 and step["sampled_id"] == ids[i]
                            and step["input_length"] == len(original["prompt_ids"])+i
                            and math.isfinite(step["unrestricted_log_probability"])
                            and step["unrestricted_log_probability"] <= 0, "trace fields")
                decoded = decoder.score(ids, record["stop_reason"] == "eos", original["input"])
                require(all(record[k] == v for k, v in decoded.items()), "raw bytes/score reconstruction")
                nll = record["teacher_forced"]
                require(nll["content_targets"] == original["content_targets"] and nll["eos_targets"] == 1
                        and math.isfinite(nll["content_nll_sum"]) and nll["content_nll_sum"] >= 0
                        and math.isfinite(nll["eos_nll_sum"]) and nll["eos_nll_sum"] >= 0, "NLL counts/finite")
            reconstructed[role] = summarize(records)
        require(reconstructed == evaluation["roles"], "metrics recomputed from records")
        verify_file(checkpoints[point["step"]])
    return report, identity(path/"run.json")


def bind_choices(reports, selection, plan):
    base_report = next(r for r in reports if r["identity"]["method"] == "full")
    baseline = {"identity": base_report["identity"],
                "checkpoint": next(c for c in base_report["checkpoints"] if c["step"] == 0)}
    bound = {}
    for method, choice in selection["selected"].items():
        entries = []
        if choice:
            for seed in plan["seeds"]:
                report = next(r for r in reports if (r["identity"]["method"], r["identity"]["learning_rate"], r["identity"]["seed"])
                              == (method, choice["learning_rate"], seed))
                checkpoint = next(c for c in report["checkpoints"] if c["step"] == choice["step"])
                entries.append({"seed": seed, "identity": report["identity"], "checkpoint": checkpoint,
                                "function_key": "base" if choice["step"] == 0 else checkpoint["sha256"]})
        bound[method] = entries
    return baseline, bound


def validate_selection(selection):
    require(selection["schema"] == "lab122-public-selection-v1" and
            selection["confirmation_results_used"] is False, "development-only selection")
    require(selection["selector_source_sha256"] == digest_file(Path(__file__)), "selector source changed")
    reports = [json.loads(verify_file(entry).read_bytes()) for entry in selection["all_trial_reports"]]
    require(all(r["identity"]["cohort"] == selection["cohort"] for r in reports), "selection cohort")
    plan, _ = contracts()
    arithmetic = choose(reports, plan)
    require(arithmetic == selection["arithmetic"], "selection arithmetic changed")
    baseline, bound = bind_choices(reports, arithmetic, plan)
    require(baseline == selection["baseline"] and bound == selection["selected_checkpoints"], "selected checkpoint bindings changed")
    return reports


def run(run_paths, output, tokenizer_directory):
    output = Path(output)
    require(not output.exists(), "selection output already exists")
    plan, _ = contracts()
    decoder = ByteVocabulary(tokenizer_directory)
    pairs = [validate_run(path, decoder) for path in run_paths]
    reports, artifacts = [p[0] for p in pairs], [p[1] for p in pairs]
    require(reports and all(r["identity"]["cohort"] == reports[0]["identity"]["cohort"] for r in reports), "one cohort only")
    selection = choose(reports, plan)
    baseline, bound = bind_choices(reports, selection, plan)
    result = {"schema": "lab122-public-selection-v1", "cohort": reports[0]["identity"]["cohort"],
              "method": "predeclared validation selection", "arithmetic": selection, "baseline": baseline,
              "selected_checkpoints": bound, "all_trial_reports": artifacts,
              "selector_source_sha256": digest_file(Path(__file__)), "selection_python": platform.python_version(),
              "confirmation_results_used": False}
    write_json(output, result)
    return {"output": str(output), "sha256": digest_file(output),
            "selected": {m: None if c is None else {"lr": c["learning_rate"], "step": c["step"]}
                         for m, c in selection["selected"].items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", nargs="+", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--tokenizer", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.runs, args.output, args.tokenizer)))
