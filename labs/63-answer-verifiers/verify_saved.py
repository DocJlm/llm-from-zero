"""Replay diagnostics; this is not an independent proof of checker correctness."""
if not __debug__:
    raise RuntimeError("Saved-result checks require assertions: remove -O and PYTHONOPTIMIZE.")

from pathlib import Path
import argparse
import json

from run_lab import LAB, SOURCE_PATHS, evaluate, identity, new_state


def verify_generation_sources(recorded):
    current = [identity(path) for path in SOURCE_PATHS]
    if recorded == current:
        return "current_generation_sources"
    # Only this exact historical driver is supported; all other rows stay strict.
    historical = {
        "path": "labs/63-answer-verifiers/run_lab.py", "bytes": 5644,
        "sha256": "7818b72689bdd236811f957d3e2704666c9d2ed5bf478fecb496dab4b85bd6c5",
    }
    archived = identity(LAB / "archived-source/cpu-formal-v1/run_lab.py")
    if any(archived[key] != historical[key] for key in ("bytes", "sha256")):
        raise ValueError("Historical driver archive identity does not match")
    legacy = [historical if row["path"] == historical["path"] else row for row in current]
    if recorded != legacy:
        raise ValueError("Unknown or modified generation source list")
    return "known_cpu_formal_v1_driver_archive"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    report_path = output / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["schema"] == "answer-verifiers-report-v1"
    generation_match = verify_generation_sources(report["context"]["generation_sources"])
    assert report["context"]["scope"] == {
        "model_calls": 0, "training_steps": 0, "random_samples": 0,
        "arbitrary_code_execution": 0, "candidate_origin": "hand-authored fixture",
    }
    fixture = json.loads((LAB / "fixtures.json").read_text(encoding="utf-8"))
    reconstructed = evaluate(fixture, new_state())
    assert report["results"] == reconstructed
    assert json.loads((output / "context.json").read_text(encoding="utf-8")) == report["context"]
    print(json.dumps({"status": "pass", "scope": "identity checks and diagnostic replay, not independent mathematical proof",
                      "generation_match": generation_match,
                      "replayed_cases": reconstructed["calls_completed"],
                      "verification_tool": identity(Path(__file__)),
                      "report": identity(report_path)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
