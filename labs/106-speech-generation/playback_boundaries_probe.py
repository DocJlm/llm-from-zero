"""Separate predeclared boundary checks; never overwrite the primary first run."""
import argparse
import json
import platform
import traceback
from datetime import datetime, timezone
from pathlib import Path

from playback_events import simulate, validate_input
from playback_events_probe import ROOT, HERE, identity, write_json, audit_trace


def run(output):
    if not __debug__:
        raise ValueError("Run without Python optimization")
    output = output.resolve()
    if not output.is_relative_to(ROOT) or output.exists():
        raise ValueError("Choose a new output directory inside this repository")
    receipt_path = ROOT / "research/speech-generation-playback-boundaries-spec-v1.json"
    receipt = json.loads(receipt_path.read_text("utf-8"))
    for tag in receipt["implementation"] + [receipt["input"], receipt["primary_first_run_report"]]:
        if identity(ROOT / tag["path"]) != tag:
            raise ValueError("Supplemental input, implementation or primary report differs from receipt")
    input_path = ROOT / receipt["input"]["path"]
    data = json.loads(input_path.read_text("utf-8"))
    if data["actual_results"] is not None or len(data["cases"]) != 14:
        raise ValueError("Supplemental input contract changed")
    for case in data["cases"]:
        if "expected_exception" not in case:
            validate_input(case["runtime_input"])
    output.mkdir(parents=True, exist_ok=False)
    (output / "authored-inputs.json").write_bytes(input_path.read_bytes())
    checks, traces = [], {}
    for case in data["cases"]:
        record = {"id": case["id"], "name": case["name"], "passed": False,
                  "expected": case.get("expected_exception", case["expected_generations"])}
        checks.append(record)
        try:
            if "expected_exception" in case:
                try:
                    result = simulate(case["runtime_input"])
                except ValueError as exc:
                    record["observed"] = {"exception_type": type(exc).__name__, "message": str(exc)}
                    assert type(exc).__name__ == case["expected_exception"]["type"]
                    assert case["expected_exception"]["message_contains"] in str(exc)
                else:
                    traces[case["id"]] = result
                    raise AssertionError("Expected runtime input rejection")
            else:
                result = simulate(case["runtime_input"])
                traces[case["id"]] = result
                record["observed"] = [{k: v for k, v in g.items() if k != "accepted_chunks"}
                                      for g in result["generations"]]
                record["audit"] = audit_trace(result)
                by_generation = {g["generation"]: g for g in result["generations"]}
                for expected in case["expected_generations"]:
                    actual = by_generation[expected["generation"]]
                    for key, value in expected.items():
                        assert actual[key] == value, (case["id"], key, actual[key], value)
                if "expected_extra" in case:
                    assert len(result["device_blocks"]) == case["expected_extra"]["device_block_count"]
                    assert result["device_blocks"][-1]["portions"] == case["expected_extra"]["last_block_portions"]
            record["passed"] = True
        except Exception as exc:
            record.update(error=repr(exc), traceback=traceback.format_exc())
    write_json(output / "traces.json", traces)
    report = {
        "kind": "authored_playback_supplemental_boundaries_not_device_measurement",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "environment": {"python": platform.python_version(), "dependencies": "standard library only"},
        "preexecution_receipt": identity(receipt_path), "frozen_input": identity(input_path),
        "implementation": receipt["implementation"] + [identity(Path(__file__))],
        "primary_first_run_report": identity(ROOT / receipt["primary_first_run_report"]["path"]),
        "checks": checks, "passed": sum(c["passed"] for c in checks), "total": len(checks),
        "scenario_traces_saved": len(traces),
        "artifacts": [identity(output / "authored-inputs.json"), identity(output / "traces.json")],
        "scope": "separate14 boundary cases; primary15 groups were not rerun; no physical audio or model",
    }
    write_json(output / "report.json", report)
    print(json.dumps({"passed": report["passed"], "total": report["total"],
                      "traces": len(traces), "report": identity(output / "report.json")}))
    return report["passed"] == report["total"] == 14 and len(traces) == 13


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    raise SystemExit(0 if run(arguments.output) else 1)
