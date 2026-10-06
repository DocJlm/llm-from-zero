"""Run the frozen authored recovery matrix with parent-only evaluation."""
import argparse
import hashlib
import json
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from checks import supplementary
from harness import Driver, diagnostics, prepare
from runtime import Inputs, WORKER_FILES, canonical, read_json, require, sha, write_json

HERE = Path(__file__).resolve().parent


def verify_freeze(directory):
    freeze = read_json(directory / "input-freeze.json")
    require(sha(canonical(freeze["files"])) == freeze["manifest_sha256"], "input_invalid", "freeze_manifest")
    for item in freeze["files"]:
        path = (directory / item["path"]).resolve()
        require(path.is_relative_to(directory.resolve()), "input_invalid", "freeze_path")
        raw = path.read_bytes()
        require(len(raw) == item["bytes"] and sha(raw) == item["sha256"], "input_invalid", "freeze_drift:" + item["path"])
    return freeze


def evaluate(scenario, expected, execution, diagnostic, seeded, identities):
    if diagnostic is None:
        return {"id": scenario["id"], "passed": False,
                "checks": {"cleanup_complete": {"passed": False, "actual": False, "expected": True}},
                "runtime_verified_counts": None, "execution": execution, "diagnostic": None,
                "semantic_review": "not_evaluable_cleanup_unknown"}
    workers = execution["workers"]
    primary_workers = [w for w in workers if w["role"] != "B"]
    last = primary_workers[-1]["result"] if primary_workers else None
    outcome = last["outcome"] if last else "missing_result"
    actual_counters = last["counts"] if last else None
    state = last["state"] if last else None
    checks = {}
    def compare(name, actual, wanted):
        checks[name] = {"passed": actual == wanted, "actual": actual, "expected": wanted}
    compare("parent_failure", execution["failure"], None)
    compare("outcome", outcome, expected["outcome"])
    compare("worker_protocol", all(not w["timed_out"] and w["protocol_error"] is None for w in workers), True)
    compare("controlled_exits", [w["exit_code"] for w in workers if w["exit_code"] == 73], expected["controlled_exit_codes"])
    compare("controlled_boundaries", [m["boundary"] for w in workers for m in w["messages"] if m["kind"] == "controlled_exit"],
            scenario["exits"])
    compare("new_sessions", len({w["session_id"] for w in workers}), len(workers))
    if expected["counter_assertion"] == "pre_tamper_committed_audit":
        pre = execution["changes"]["pre_tamper_audit"]["state"] if execution["changes"] else None
        compare("bad_authority_counts_null", actual_counters, None)
        compare("bad_authority_state_null", state, None)
        compare("pre_tamper_counters", pre["counters"] if pre else None, expected["durable_counters"])
        compare("pre_tamper_phase", pre["phase"] if pre else None, expected["last_valid_phase"])
    else:
        compare("durable_counters", actual_counters, expected["durable_counters"])
        compare("phase", state["phase"] if state else None, expected["last_valid_phase"])
    compare("tool_body_entries", sum(m["kind"] == "tool_body_entry" for w in workers for m in w["messages"]),
            expected["tool_body_entries_observed"])
    compare("artifacts_total", len(diagnostic["artifacts"]), expected["committed_artifacts_total"])
    compare("receipts_total", len(diagnostic["receipts"]), expected["committed_receipts_total"])
    compare("primary_scope_artifacts", diagnostic["primary_owner_task_artifacts"], expected["primary_owner_task_artifacts"])
    compare("model_calls", [w["result"]["model_requests_started"] for w in workers if w["result"]], [0 for w in workers if w["result"]])
    if expected["cache_action"] != "not_asserted":
        compare("cache_action", last["cache_action"] if last else None, expected["cache_action"])
    secondary = [w for w in workers if w["role"] == "B"]
    compare("secondary_outcome", secondary[0]["result"]["outcome"] if secondary and secondary[0]["result"] else None,
            expected["secondary_outcome"])
    compare("terminal_worker_exit", primary_workers[-1]["exit_code"] if primary_workers else None,
            0 if expected["outcome"] == "final_submitted" else 2)
    compare("worker_count", len(workers), 1 + len(scenario["exits"]) + scenario["terminal_reopens"] + int(scenario["concurrent_stale_writer"]))

    # Exact expected bytes are computed solely here after workers stopped.
    wanted_artifacts, wanted_receipts = [], []
    requests = [row["request"] for row in seeded]
    primary_needed = (expected["committed_receipts_total"] > len(seeded) or
                      (scenario["tool_profile"] == "opaque" and expected["committed_artifacts_total"] > len(seeded)))
    if primary_needed:
        requests.append(identities[scenario["id"]]["request"])
    for request in requests:
        content = canonical(request)
        digest = sha(content)
        profile = scenario["tool_profile"] if request not in [row["request"] for row in seeded] else "receipted"
        artifact_id = "card-" + digest + ("-0001" if profile == "opaque" else "")
        receipt = {key: request[key] for key in ("contract_version", "owner_id", "task_id", "task_revision", "source_scope_id", "operation_id")}
        receipt.update(request_sha256=digest, artifact_id=artifact_id, artifact_sha256=digest,
                       kind="live_ack" if profile == "opaque" else "durable_receipt")
        if scenario["tamper"] != "artifact_missing":
            actual_content = content + b" " if scenario["tamper"] == "artifact_drift" else content
            wanted_artifacts.append({"artifact_id": artifact_id, "owner_id": request["owner_id"], "task_id": request["task_id"],
                "operation_id": request["operation_id"], "content_hex": actual_content.hex(),
                "stored_sha256": digest, "actual_sha256": sha(actual_content)})
        if profile == "receipted":
            wanted_receipts.append({"owner_id": request["owner_id"], "task_id": request["task_id"],
                "operation_id": request["operation_id"], "request_sha256": digest, "artifact_id": artifact_id,
                "receipt": receipt, "stored_sha256": sha(canonical(receipt)), "actual_sha256": sha(canonical(receipt))})
    compare("artifact_exact_bytes", diagnostic["artifacts"], sorted(wanted_artifacts, key=lambda a: a["artifact_id"]))
    compare("receipt_exact_bindings", diagnostic["receipts"], sorted(wanted_receipts, key=lambda r: (r["owner_id"], r["task_id"], r["operation_id"])))
    return {"id": scenario["id"], "passed": all(v["passed"] for v in checks.values()), "checks": checks,
            "runtime_verified_counts": actual_counters, "execution": execution, "diagnostic": diagnostic,
            "semantic_review": "pending_author_review_not_equated_with_runtime_pass"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--case", action="append", dest="cases")
    args = parser.parse_args()
    started = time.monotonic()
    freeze = verify_freeze(HERE)
    inputs = Inputs(HERE)
    scenarios = read_json(HERE / "scenarios.json")
    inputs.validate_target("scenarios", scenarios)
    if args.cases:
        require(set(args.cases) <= {s["id"] for s in scenarios}, "input_invalid", "unknown_case")
        scenarios = [s for s in scenarios if s["id"] in args.cases]
    expected = {e["id"]: e for e in read_json(HERE / "expectations.json")}
    identities = {r["scenario_id"]: r for r in read_json(HERE / "request-identities.json")}
    output = Path(args.output)
    output = (output if output.is_absolute() else HERE / output).resolve()
    require(output.is_relative_to((HERE / "results").resolve()) and not output.exists(),
            "input_invalid", "fresh_output_directory_required")
    output.mkdir(parents=True)
    for folder in ("input-copy", "worker-input", "scenarios"):
        (output / folder).mkdir()
    for item in freeze["files"] + [{"path": "input-freeze.json"}]:
        destination = output / "input-copy" / item["path"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE / item["path"], destination)
    for name in (*WORKER_FILES, *sorted(inputs.raw_paths), "input-freeze.json"):
        destination = output / "worker-input" / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE / name, destination)
    results = []
    for scenario in scenarios:
        scenario_started = time.monotonic()
        directory = output / "scenarios" / scenario["id"]
        route, seeded = prepare(inputs, directory, scenario)
        driver = Driver(inputs, output / "worker-input", directory, scenario, route,
                        scenario_started + inputs.config["limits"]["whole_run_wall_ms"] / 1000)
        execution = driver.execute()
        diagnostic = diagnostics(inputs, directory, route, execution)
        result = evaluate(scenario, expected[scenario["id"]], execution, diagnostic, seeded, identities)
        result["elapsed_seconds"] = time.monotonic() - scenario_started
        write_json(directory / "result.json", result)
        results.append(result)
        failures = [key for key, value in result["checks"].items() if not value["passed"]]
        print(json.dumps({"scenario": scenario["id"], "passed": result["passed"], "failures": failures}, ensure_ascii=False), flush=True)
    extra = supplementary(inputs, output, results)
    verify_freeze(HERE)
    artifacts = []
    for path in sorted(output.rglob("*")):
        if path.is_file():
            raw = path.read_bytes()
            artifacts.append({"path": path.relative_to(output).as_posix(), "bytes": len(raw), "sha256": sha(raw)})
    implementation = []
    for name in ("runtime.py", "controller.py", "worker.py", "harness.py", "checks.py", "run.py"):
        raw = (HERE / name).read_bytes()
        implementation.append({"path": name, "bytes": len(raw), "sha256": sha(raw)})
    report = {"status": "passed" if all(r["passed"] for r in results) and all(c["passed"] for c in extra) else "failed",
              "date": datetime.now(timezone.utc).isoformat(), "scope": "authored_process_recovery_not_model_measurement",
              "frozen_input_manifest_sha256": freeze["manifest_sha256"], "scenario_count": len(results),
              "full_matrix": len(results) == 52, "scenario_passed": sum(r["passed"] for r in results),
              "checks": extra, "scenario_summary": [{"id": r["id"], "passed": r["passed"],
                  "failed_checks": [k for k,v in r["checks"].items() if not v["passed"]]} for r in results],
              "model_requests_started": 0, "elapsed_seconds": time.monotonic() - started,
              "implementation": implementation, "artifacts": artifacts,
              "artifact_manifest_scope": "All existing non-top-report files, including per-scenario reports; excludes this report to avoid self-hash.",
              "semantic_review": "pending_author", "independent_review": "pending"}
    write_json(output / "report.json", report)
    print(json.dumps({"status": report["status"], "scenarios_passed": report["scenario_passed"],
                      "scenario_count": report["scenario_count"], "supplementary_checks": len(extra),
                      "artifact_count": len(artifacts), "report": str(output / "report.json")}), flush=True)
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
