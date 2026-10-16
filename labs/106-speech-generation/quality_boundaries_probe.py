"""Run seven separately frozen boundary cases without replacing the first C run."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import traceback

from quality_coverage import analyze
from quality_coverage_probe import ROOT, identity, write_json, expect


def run(output):
    if not __debug__:
        raise ValueError("Run without Python optimization")
    output = output.resolve()
    if not output.is_relative_to(ROOT) or output.exists():
        raise ValueError("Choose a new output directory inside this repository")
    receipt_path = ROOT / "research/speech-generation-quality-boundaries-spec-v1.json"
    receipt = json.loads(receipt_path.read_text("utf-8"))
    for tag in [receipt["input"], *receipt["implementation"], *receipt["primary_first_result_files"]]:
        if identity(ROOT / tag["path"]) != tag:
            raise ValueError("Supplemental input, implementation or first result differs from receipt")
    input_path = ROOT / receipt["input"]["path"]
    data = json.loads(input_path.read_text("utf-8"))
    if data["actual_results"] is not None or len(data["cases"]) != 7:
        raise ValueError("Supplemental contract changed")
    if identity(ROOT / data["base_input"]["path"]) != data["base_input"]:
        raise ValueError("Base input differs from receipt")
    base = json.loads((ROOT / data["base_input"]["path"]).read_text("utf-8"))["payload"]
    output.mkdir(parents=True, exist_ok=False)
    (output / "authored-inputs.json").write_bytes(input_path.read_bytes())
    checks, saved = [], {}
    for case in data["cases"]:
        record = {"id": case["id"], "name": case["name"], "expected": case["expected"], "passed": False}
        checks.append(record)
        try:
            changed = deepcopy(base)
            for op in case["operations"]:
                cursor = changed
                for key in op["path"][:-1]:
                    cursor = cursor[key]
                key = op["path"][-1]
                if op["op"] == "set":
                    cursor[key] = deepcopy(op["value"])
                elif op["op"] == "append":
                    cursor[key].append(deepcopy(op["value"]))
                else:
                    raise ValueError("Unknown supplemental edit")
            unchanged = deepcopy(changed)
            result = analyze(changed)
            saved[case["id"]] = result
            assert changed == unchanged
            record["observed"] = {k: v for k, v in result.items() if k != "records"}
            expect(result, case["expected"], case["id"])
            record["passed"] = True
        except Exception as exc:
            record.update(error=repr(exc), traceback=traceback.format_exc())
    for tag in receipt["primary_first_result_files"]:
        assert identity(ROOT / tag["path"]) == tag
    write_json(output / "normalized-records.json", saved)
    report = {
        "kind": "authored_quality_boundary_checks_not_listening_or_model_results",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "environment": {"python": platform.python_version(), "dependencies": "standard library only"},
        "preexecution_receipt": identity(receipt_path), "frozen_input": identity(input_path),
        "implementation": [*receipt["implementation"], identity(Path(__file__))],
        "checks": checks, "passed": sum(c["passed"] for c in checks), "total": len(checks),
        "primary_first_result_files": receipt["primary_first_result_files"],
        "artifacts": [identity(output / "authored-inputs.json"), identity(output / "normalized-records.json")],
        "scope": "seven separate boundaries; primary12 not rerun; no audio, listeners, model or device",
    }
    write_json(output / "report.json", report)
    print(json.dumps({"passed": report["passed"], "total": report["total"],
                      "report": identity(output / "report.json")}))
    return report["passed"] == report["total"] == 7


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.output) else 1)
