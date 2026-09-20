"""Run the fixed diagnostic cases and preserve actual results in a new folder."""
if not __debug__:
    raise RuntimeError("Diagnostic checks require assertions: remove -O and PYTHONOPTIMIZE.")

from pathlib import Path
import argparse
from datetime import datetime, timezone
import hashlib
import json
import platform
import sys
import traceback

from checker import case_text, grade

LAB = Path(__file__).resolve().parent
ROOT = LAB.parents[1]
SOURCE_PATHS = (
    LAB / "checker.py",
    LAB / "fixtures.json",
    LAB / "run_lab.py",
    ROOT / "research/reading/verifier-course-design.md",
)


def identity(path):
    path = Path(path).resolve()
    data = path.read_bytes()
    try:
        name = path.relative_to(ROOT).as_posix()
    except ValueError:
        name = path.as_posix()
    return {"path": name, "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def write_new(path, value):
    with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def evaluate(fixture, state):
    """The caller owns state so a later failure retains completed cases."""
    assert fixture["schema"] == "answer-verifiers-fixtures-v1"
    tasks = {task["id"]: task for task in fixture["tasks"]}
    assert len(tasks) == len(fixture["tasks"])
    case_ids = [case["id"] for case in fixture["cases"]]
    assert len(case_ids) == len(set(case_ids))
    for case in fixture["cases"]:
        state["current_case"] = case["id"]
        state["calls_started"] += 1
        text = case_text(case)
        result = grade(tasks[case["task"]], text, fixture["contract"])
        state["calls_completed"] += 1
        state["cases"].append({
            "id": case["id"], "task": case["task"], "text": text,
            "expected": case["expected"], "why": case["why"], "result": result,
        })
        assert result["status"] == case["expected"], (case["id"], result)
        state["status_checks_passed"] += 1
    state["current_case"] = None

    # These compare already evaluated cases; they do not call the checker again.
    by_id = {row["id"]: row["result"] for row in state["cases"]}
    groups = {
        "half_representations": ("fraction", "fraction_reduced", "fraction_decimal", "fullwidth"),
        "length_representations": ("meters", "centimeters", "unit_alias"),
    }
    for name, members in groups.items():
        values = [by_id[key]["converted"] for key in members]
        assert values == ["1/2"] * len(members), (name, values)
        state["cross_case_checks"].append({"name": name, "values": values, "expected": "1/2"})
    boundary_ids = ("tolerance_upper_boundary", "tolerance_lower_boundary", "tolerance_converted")
    for key in boundary_ids:
        assert by_id[key]["absolute_error"] == by_id[key]["threshold"] == "1/50"
    state["cross_case_checks"].append({"name": "inclusive_tolerance_boundaries", "case_ids": list(boundary_ids), "expected_error_and_threshold": "1/50"})
    assert by_id["wrong_number"]["reward"] == {"correctness": "0", "format": "1/10", "total": "1/10"}
    assert by_id["wrong_reason_correct_end"]["reward"] == {"correctness": "1", "format": "1/10", "total": "11/10"}
    assert by_id["correct_value_missing_marker"]["reward"]["total"] == "0"
    state["cross_case_checks"].append({"name": "reward_and_reasoning_boundary", "scope": "A correct final value earns full declared reward even when the authored explanation is wrong; format alone earns 1/10."})
    return state


def new_state():
    return {"current_case": None, "calls_started": 0, "calls_completed": 0,
            "status_checks_passed": 0, "cases": [], "cross_case_checks": []}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    # This must fail before touching an existing run, including its failure file.
    output.mkdir(parents=True, exist_ok=False)
    state = new_state()
    context = {"started_utc": datetime.now(timezone.utc).isoformat(),
               "python": platform.python_version(),
               "scope": {"model_calls": 0, "training_steps": 0, "random_samples": 0,
                         "arbitrary_code_execution": 0, "candidate_origin": "hand-authored fixture"},
               "generation_sources": []}
    try:
        context["generation_sources"] = [identity(path) for path in SOURCE_PATHS]
        write_new(output / "context.json", context)
        fixture = json.loads((LAB / "fixtures.json").read_text(encoding="utf-8"))
        evaluate(fixture, state)
        report = {"schema": "answer-verifiers-report-v1", "context": context,
                  "completed_utc": datetime.now(timezone.utc).isoformat(), "results": state}
        write_new(output / "report.json", report)
        print(json.dumps({"status": "pass", "cases": state["status_checks_passed"],
                          "cross_case_checks": len(state["cross_case_checks"]),
                          "report": str(output / "report.json")}, ensure_ascii=False))
    except Exception as error:
        failure = {"context": context, "results_so_far": state,
                   "exception": type(error).__name__, "message": str(error),
                   "traceback": traceback.format_exc(),
                   "missing_scope": "Current case may not have returned; no unevaluated cases are marked passed."}
        try:
            write_new(output / "failure.json", failure)
        except Exception as storage_error:
            print(f"Could not save failure evidence: {storage_error}", file=sys.stderr)
        raise


if __name__ == "__main__":
    main()
