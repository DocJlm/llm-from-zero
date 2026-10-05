"""Execute the chapter's saved-result reader and two new exercise spot checks.

These are explicit post-authoring checks, not replacements for frozen Lab93
reference results and not a repetition of its full suite or reference CLI.
"""
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path
import hashlib
import io
import json
import os
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "research/reading/application-agent-control-course-candidate.md"
OUTPUT = ROOT / "research/application-agent-control-chapter-checks.json"


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    assert not OUTPUT.exists(), "Do not replace prior chapter-check evidence."
    os.chdir(ROOT)
    text = CANDIDATE.read_text(encoding="utf-8")
    blocks = re.findall(r"^```python\n([\s\S]*?)^```", text, re.MULTILINE)
    assert len(blocks) == 1
    expected_output = re.findall(r"^```text\n([\s\S]*?)^```", text, re.MULTILINE)
    assert len(expected_output) == 1
    stream = io.StringIO()
    with redirect_stdout(stream):
        exec(compile(blocks[0], "<1511 saved-result reader>", "exec"), {"__name__": "__chapter_reader__"})
    assert stream.getvalue() == expected_output[0]

    sys.path.insert(0, str(ROOT / "labs/93-agent-control"))
    from inputs import load_bundle
    from controller import run_authored
    bundle = load_bundle()
    original = next(s for s in bundle.data["scenarios.json"] if s["scenario_id"] == "S13")
    expected = [
        ("exercise2_decisions3", {"max_decisions": 3}, "decision_budget",
         {"decisions_started": 3, "tool_attempts_started": 2, "tool_body_calls": 1,
          "tool_body_returns": 1, "observations_accepted": 1, "retry_attempts_started": 1,
          "replays": 1, "consecutive_no_progress": 0, "logical_elapsed_ms": 0, "model_requests_started": 0}, ["T01"]),
        ("exercise2_attempts1", {"max_tool_attempts": 1}, "tool_budget",
         {"decisions_started": 3, "tool_attempts_started": 1, "tool_body_calls": 0,
          "tool_body_returns": 0, "observations_accepted": 0, "retry_attempts_started": 0,
          "replays": 1, "consecutive_no_progress": 2, "logical_elapsed_ms": 0, "model_requests_started": 0}, []),
    ]
    spot_checks = []
    for case_id, overrides, stop, counters, evidence in expected:
        scenario = deepcopy(original)
        scenario["budget_overrides"] = overrides
        result, raw = run_authored(bundle, scenario)
        assert result["stop_reason"] == stop
        assert result["counters"] == counters
        assert result["evidence_doc_ids"] == evidence
        assert result["final_check"] == "not_checked" and result["deliverable"] is False
        assert all(raw[e["decision_index"]] == bundle.raw[e["raw_file"]["path"]] for e in original["events"])
        spot_checks.append({"case_id": case_id, "source_scenario_id": "S13",
                            "budget_overrides": overrides, "stop_reason": stop,
                            "counters": counters, "evidence_doc_ids": evidence,
                            "final_check": result["final_check"], "deliverable": False,
                            "processed_step_codes": result["processed_step_codes"],
                            "scope": "Fresh in-memory run instance using the original S13 raw events with only these budget overrides. Not the original reference-v1/S13 outcome."})
    report = {"date": "2026-10-06", "all_passed": True,
              "candidate_at_check": identity(CANDIDATE),
              "script": identity(Path(__file__).resolve()),
              "reader": {"code_sha256": hashlib.sha256(blocks[0].encode("utf-8")).hexdigest(),
                         "output": stream.getvalue(), "exact_match": True,
                         "scope": "Reads saved run.json files only."},
              "exercise_spot_checks": spot_checks,
              "controller": identity(ROOT / "labs/93-agent-control/controller.py"),
              "reference_report": identity(ROOT / "labs/93-agent-control/results/reference-v1/report.json"),
              "original_freeze": identity(ROOT / "research/application-agent-control-lab-freeze.json"),
              "full_reference_cli_rerun": False, "model_execution": False,
              "tokenizer_execution": False, "new_primary_reading": False,
              "independent_review": False}
    with OUTPUT.open("xb") as stream:
        stream.write((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(json.dumps({"all_passed": True, "reader_exact_output": True,
                      "new_budget_spot_checks": len(spot_checks), "reference_cli_rerun": False,
                      "report": identity(OUTPUT)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
