"""Write one inspectable offline Lab93 run; existing output is never replaced."""
from collections import Counter
from importlib.metadata import version
from pathlib import Path
import argparse
import json
import platform
import sys
import time

from controller import run_authored, run_workflow
from inputs import ROOT, LAB, InputError, apply_diagnostic, load_bundle
from protocol import byte_identity, canonical


def save_bytes(base, relative, raw):
    path = base / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)
    return {"path": Path(relative).as_posix(), **byte_identity(raw)}


def save_json(base, relative, value):
    return save_bytes(base, relative, json.dumps(
        value, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8") + b"\n")


def attach_review(result, raw_responses, review):
    if review is None:
        return {"status": "not_scored", "reason": "No author review applies to this mechanical outcome."}
    if result["final_check"] != "needs_support_review":
        return {"status": "not_scored", "reason": "Mechanical final check did not reach support review."}
    raw = raw_responses.get(review["final_decision_index"])
    binding = {key: review["raw_final"][key] for key in ("bytes", "sha256")}
    if raw is None or byte_identity(raw) != binding:
        return {"status": "not_scored", "reason": "Author review is bound to different raw final bytes."}
    n = len(review["claim_support"])
    return {"status": "author_review_applied", "independent": False, "blind": False,
            "task_accepted": review["task_accepted"], "claim_count": n,
            "claim_support_count": sum(review["claim_support"]),
            "claim_support_ratio": sum(review["claim_support"]) / n if n else None,
            "citation_support_count": sum(review["citation_support"]),
            "citation_support_ratio": sum(review["citation_support"]) / n if n else None,
            "scope_honest": review["scope_honest"], "reason": review["reason"],
            "raw_final_identity": binding, "source_review": review,
            "scope": "Author judgment on an authored/code-workflow example; never a model score."}


def invalid_diagnostics(bundle, specifications):
    records = []
    for spec in specifications:
        try:
            apply_diagnostic(bundle, spec)
            actual, detail = "accepted", ""
        except InputError as exc:
            actual, detail = exc.code, exc.detail
        records.append({"id": spec["id"], "expected_error": spec["expected_error"],
                        "actual_error": actual, "matches_design": actual == spec["expected_error"],
                        "detail": detail, "mutation": spec,
                        "scope": "A single diagnostic in-memory mutation; no on-disk input changed."})
    return records


def execute(output):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    bundle = load_bundle()
    # Only the report layer reads semantic reviews. The controller never sees them.
    reviews = {r["scenario_id"]: r for r in json.loads(bundle.input_bytes["manual-reviews.json"])["reviews"]}
    invalids = json.loads(bundle.input_bytes["invalid-inputs.json"])["cases"]
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    for relative, raw in bundle.input_bytes.items():
        save_bytes(output, "inputs/" + relative, raw)
    save_bytes(output, "inputs/freeze.json", bundle.freeze_bytes)
    for relative, raw in bundle.source_bytes.items():
        save_bytes(output, "source-snapshots/" + relative, raw)
    for name in ["protocol.py", "inputs.py", "controller.py", "replay.py", "test_controller.py", "README.md", "requirements.txt"]:
        save_bytes(output, "code/" + name, (LAB / name).read_bytes())
    summaries = []
    run_groups = [(bundle.data["scenarios.json"], run_authored),
                  (bundle.data["workflow-cases.json"], run_workflow)]
    for specs, runner in run_groups:
        for spec in specs:
            result, raw_responses = runner(bundle, spec)
            sid = result["scenario_id"]
            root = f"runs/{sid}"
            result["raw_response_files"] = [
                save_bytes(output, f"{root}/raw/d{n:02d}.txt", raw)
                for n, raw in sorted(raw_responses.items())]
            result["request_message_files"] = [
                save_bytes(output, f"{root}/requests/d{n:02d}.json", canonical(request["messages"]))
                for n, request in enumerate(result["requests"], 1)]
            result["delivered_return_files"] = [
                save_bytes(output, f"{root}/tool-returns/{a['execution_id']}.json", canonical(a["delivered_return"]))
                for a in result["tool_attempts"] if "delivered_return" in a]
            result["author_review"] = attach_review(result, raw_responses, reviews.get(sid))
            run_identity = save_json(output, f"{root}/run.json", result)
            summaries.append({
                **{k: result[k] for k in ["scenario_id", "task_id", "actor_id", "origin", "stop_reason",
                                         "final_check", "deliverable", "counters", "evidence_doc_ids", "wall_seconds"]},
                "author_review": result["author_review"], "run": run_identity})
    diagnostics = invalid_diagnostics(bundle, invalids)
    save_json(output, "invalid-diagnostics.json", diagnostics)
    groups = {}
    for origin in ["authored_replay", "code_workflow"]:
        selected = [s for s in summaries if s["origin"] == origin]
        groups[origin] = {"runs": len(selected), "stop_reasons": dict(Counter(s["stop_reason"] for s in selected)),
                          "counter_totals": {k: sum(s["counters"][k] for s in selected) for k in selected[0]["counters"]},
                          "aggregation_scope": "Controller accounting over teaching cases, not independent model-task accuracy."}
    applied = [s["author_review"] for s in summaries if s["author_review"]["status"] == "author_review_applied"]
    artifacts = [{"path": p.relative_to(output).as_posix(), **byte_identity(p.read_bytes())}
                 for p in sorted(output.rglob("*")) if p.is_file()]
    report = {
        "schema_version": "agent-control-run-report-v1",
        "input_freeze_identity": byte_identity(bundle.freeze_bytes), "input_files": len(bundle.freeze_files),
        "environment": {"python": sys.version, "platform": platform.platform(), "jsonschema": version("jsonschema")},
        "execution_scope": {"model_requests": 0, "tokenizer_loaded": False, "network_tools": False,
                            "logical_clock": "fixture-controlled; not measured API latency", "cloud_gpu": False,
                            "code_workflow_uses_golden": False, "independent_review": False},
        "groups": groups, "runs": summaries,
        "author_review_summary": {"applied": len(applied), "accepted": sum(r["task_accepted"] for r in applied),
                                  "not_accepted": sum(not r["task_accepted"] for r in applied),
                                  "not_scored": len(summaries) - len(applied),
                                  "scope": "Authored semantic judgments, no model quality estimate."},
        "invalid_diagnostics": {"cases": len(diagnostics), "matches_design": sum(r["matches_design"] for r in diagnostics)},
        "generation_design": {"status": "not_executed", "file": "inputs/generation-design.json", "planned_model_runs": 6},
        "wall_seconds": time.perf_counter() - started,
        "wall_scope": "End-to-end local snapshot/replay/export time; no model loading or generation.",
        "artifacts": artifacts,
    }
    identity = save_json(output, "report.json", report)
    return report, identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report, identity = execute(args.output)
    print(json.dumps({"output": str(args.output.resolve()), "report": identity,
                      "runs": len(report["runs"]), "invalid_diagnostics": report["invalid_diagnostics"],
                      "author_review_summary": report["author_review_summary"], "model_requests": 0},
                     ensure_ascii=False))
    if report["invalid_diagnostics"]["matches_design"] != report["invalid_diagnostics"]["cases"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
