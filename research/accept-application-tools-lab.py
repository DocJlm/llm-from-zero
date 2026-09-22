"""Read back the saved Lab86 run; do not execute any tools or replay scenarios."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/86-limited-tools"
OUT = LAB / "results/reference-v1"


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    report = read_json(OUT / "report.json")
    expected = read_json(LAB / "expectations.json")
    rows = {row["scenario_id"]: row for row in [
        json.loads(line) for line in (LAB / "fixtures.jsonl").read_text(encoding="utf-8").splitlines()]}
    for item in report["artifacts"]:
        raw = (OUT / item["path"]).read_bytes()
        assert len(raw) == item["bytes"] and hashlib.sha256(raw).hexdigest() == item["sha256"]
    actual_files = {path.relative_to(OUT).as_posix() for path in OUT.rglob("*") if path.is_file()}
    assert actual_files == {"report.json"} | {item["path"] for item in report["artifacts"]}
    for name in ("replay.py", "task.json", "cards.json", "parameters.json", "answer.schema.json", "requirements.txt", "fixtures.jsonl"):
        assert (OUT / "sources" / name).read_bytes() == (LAB / name).read_bytes()
    assert (LAB / "parameters.json").read_bytes() == (ROOT / "research/reading/application-tools-parameters-v1.json").read_bytes()
    assert (LAB / "answer.schema.json").read_bytes() == (ROOT / "labs/85-structured-output/schema.json").read_bytes()
    cases, raw_count = [], 0
    for summary in report["summaries"]:
        run = read_json(OUT / "cases" / (summary["run_id"] + ".json"))
        expect = expected[run["scenario_id"]]
        for key in ("run_status", "deliverable", "human_review"):
            assert run[key] == expect[key]
        assert [event["code"] for event in run["events"]] == expect["event_codes"]
        assert run["counts"] == summary["counts"]
        for key in ("adaptation_attempts_started", "tool_body_calls", "tool_body_returns",
                    "successful_observations", "replays"):
            assert run["counts"][key] == expect[key]
        for event, step in zip(run["events"], rows[run["scenario_id"]]["steps"], strict=True):
            assert (OUT / event["raw"]["path"]).read_bytes() == step["raw_proposal"].encode("utf-8")
            raw_count += 1
        cases.append(run)
    assert Counter(run["run_status"] for run in cases) == report["status_counts"]
    counts = {key: sum(run["counts"][key] for run in cases) for key in report["counts"]}
    assert counts == report["counts"]
    payload = {
        "checked_utc": datetime.now(timezone.utc).isoformat(),
        "all_passed": True,
        "scope": "Readback of the actual reference-v1 CLI output: all artifacts, raw inputs, saved cases, independent author expectations and current source identities. No additional tool/model execution.",
        "scenarios": len(rows), "runs": len(cases), "raw_proposals_preserved": raw_count,
        "non_report_artifacts_verified": len(report["artifacts"]),
        "status_counts": report["status_counts"], "execution_counts": report["counts"],
        "tests": {"groups": 6, "passed": 6, "initial_run_passed": True,
                  "command_output_chunk": "0633c8", "log": identity(ROOT / "research/application-tools-tests-v1.log")},
        "reference_cli": {"exit_code": 0, "command_output_chunk": "068193",
                          "log": identity(ROOT / "research/application-tools-run-v1.log")},
        "files": [identity(LAB / name) for name in (
            "replay.py", "test_replay.py", "task.json", "cards.json", "parameters.json",
            "answer.schema.json", "fixtures.jsonl", "expectations.json", "README.md", "requirements.txt")],
        "report": identity(OUT / "report.json"), "independent_review": "not_performed",
        "not_tested": ["model/API/SDK", "actual network timeouts", "thread cancellation",
                       "persistent recovery", "parallel calls", "external writes", "model prompt-injection behavior"],
    }
    with (ROOT / "research/application-tools-lab-validation.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({key: payload[key] for key in (
        "all_passed", "scenarios", "runs", "raw_proposals_preserved", "non_report_artifacts_verified",
        "status_counts", "execution_counts")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
