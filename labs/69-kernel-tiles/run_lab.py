"""Run exactly three fixed, standard-library CPU examples into a NEW directory."""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys

import mechanisms


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CONFIG_SHA256 = "5192e8a99c9dbb473bc23f25d9ecbf148d8c17731f51b867337393035630ee7c"
DESIGN_PATH = "research/reading/training-systems-triton-design.md"
DESIGN_SHA256 = "5036fa64678164738a040c6ee24ecfb1c390555f98ba2c83d6d3bcd84cc1615a"


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def write_json_new(path, value):
    # Existing files are never overwritten, even inside a newly created directory.
    text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)
    data = path.read_bytes()
    return {"path": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def actual_counts(records, exp_counts):
    return {
        "groups_started": len(records),
        "groups_completed": sum(r["complete"] for r in records),
        "candidate_calls_attempted": sum(r["calls"]["candidate"]["attempted"] for r in records),
        "candidate_calls_completed": sum(r["calls"]["candidate"]["completed"] for r in records),
        "reference_calls_attempted": sum(r["calls"]["reference"]["attempted"] for r in records),
        "reference_calls_completed": sum(r["calls"]["reference"]["completed"] for r in records),
        "valid_outputs_written": sum(sum(r["writes_per_output"]) for r in records),
        "outputs_in_completed_groups": sum(len(r["output"]) for r in records if r["complete"]),
        "math_exp": exp_counts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path,
                        help="new result directory; a relative path is relative to the current working directory")
    args = parser.parse_args()
    config_path = HERE / "config.json"
    config_bytes = config_path.read_bytes()
    if hashlib.sha256(config_bytes).hexdigest() != CONFIG_SHA256:
        raise ValueError("config.json differs from the approved fixed fixture; no work has run")
    config = json.loads(config_bytes)
    source_paths = [HERE / name for name in ("run_lab.py", "mechanisms.py", "config.json", "README.md")]
    sources = [identity(path) for path in source_paths]
    design = identity(ROOT / DESIGN_PATH)
    if design["sha256"] != DESIGN_SHA256:
        raise ValueError("frozen design identity differs; no work has run")
    lineage = {"generating_sources": sources, "design": design,
               "research_freeze": identity(ROOT / "research/reading/training-systems-triton-freeze.json")}
    # Preflight failures above do not create a result directory or call a mechanism.
    destination = args.output.resolve()
    destination.mkdir(parents=True, exist_ok=False)
    records = []
    exp_counts = {"attempted": 0, "completed": 0,
                  "by_path": {"candidate": {"attempted": 0, "completed": 0},
                              "reference": {"attempted": 0, "completed": 0}}}
    report = {
        "schema": "lab69-result-v1", "complete": False, "stage": "run_start_save",
        "scope": config["scope"], "address_unit": "element", "config": config,
        "lineage": lineage,
        "environment": {"python": sys.version, "implementation": platform.python_implementation(),
                        "platform": platform.platform(), "optimization": sys.flags.optimize},
        "groups": records, "saved_files": [], "error": None,
        "execution_boundary": "Only the three fixed CPU candidates and their references. No GPU, model, training, timing, random sampling or benchmark invocation.",
    }
    try:
        start = {key: report[key] for key in ("schema", "scope", "address_unit", "config", "lineage", "environment")}
        start["status"] = "started; consult report.json for final status"
        report["saved_files"].append(write_json_new(destination / "run-start.json", start))
        # These wrappers defer all candidate/reference work until the counted call.
        groups = [
            ("V", 13, mechanisms.vector_candidate, mechanisms.vector_reference, mechanisms.vector_checks),
            ("S", 15, lambda r: mechanisms.softmax_candidate(r, exp_counts),
             lambda: mechanisms.softmax_reference(exp_counts), mechanisms.softmax_checks),
            ("M", 35, mechanisms.matrix_candidate, mechanisms.matrix_reference, mechanisms.matrix_checks),
        ]
        for name, size, candidate, reference, validate in groups:
            record = mechanisms.new_record(name, size)
            records.append(record)
            report["stage"] = f"{name}:candidate"
            record["stage"] = "candidate"
            record["calls"]["candidate"]["attempted"] += 1
            candidate(record)
            record["calls"]["candidate"]["completed"] += 1
            report["stage"] = f"{name}:reference"
            record["stage"] = "reference"
            record["calls"]["reference"]["attempted"] += 1
            record["reference"] = reference()
            record["calls"]["reference"]["completed"] += 1
            report["stage"] = f"{name}:checks"
            record["stage"] = "checks"
            validate(record)
            record["complete"] = True
            record["stage"] = "complete"
            report["stage"] = f"{name}:save"
            report["saved_files"].append(write_json_new(destination / f"{name}.json", record))
        report["stage"] = "final_budget_checks"
        counts = actual_counts(records, exp_counts)
        expected_counts = {
            "groups_started": 3, "groups_completed": 3,
            "candidate_calls_attempted": 3, "candidate_calls_completed": 3,
            "reference_calls_attempted": 3, "reference_calls_completed": 3,
            "valid_outputs_written": 63, "outputs_in_completed_groups": 63,
        }
        if any(counts[key] != value for key, value in expected_counts.items()):
            raise ValueError("actual group/call/output count differs from the fixed successful budget")
        if exp_counts != {"attempted": 30, "completed": 30,
                          "by_path": {"candidate": {"attempted": 15, "completed": 15},
                                      "reference": {"attempted": 15, "completed": 15}}}:
            raise ValueError("actual exponential counts differ from 15 candidate + 15 reference")
        report["complete"] = True
        report["stage"] = "complete"
    except Exception as error:
        # records belongs to this driver, including the current unfinished group.
        # Completed groups have already been written separately; do not rerun them.
        report["error"] = {"type": type(error).__name__, "message": str(error), "stage": report["stage"]}
    report["actual"] = actual_counts(records, exp_counts)
    report["completed_groups"] = [r["group"] for r in records if r["complete"]]
    try:
        write_json_new(destination / "report.json", report)
    except Exception as error:
        # Best effort only: disk failure/power loss cannot guarantee a saved report.
        print(f"Could not save final report: {type(error).__name__}: {error}", file=sys.stderr)
        print(json.dumps(report, ensure_ascii=False, allow_nan=False), file=sys.stderr)
        return 1
    print(json.dumps({"complete": report["complete"], "completed_groups": report["completed_groups"],
                      "actual": report["actual"], "report": str(destination / "report.json")}, ensure_ascii=False))
    return 0 if report["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
