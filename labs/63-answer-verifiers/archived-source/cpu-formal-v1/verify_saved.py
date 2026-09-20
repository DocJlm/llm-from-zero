"""Replay diagnostics; this is not an independent proof of checker correctness."""
from pathlib import Path
import argparse
import json

from run_lab import LAB, SOURCE_PATHS, evaluate, identity, new_state


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    report_path = output / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["schema"] == "answer-verifiers-report-v1"
    assert report["context"]["generation_sources"] == [identity(path) for path in SOURCE_PATHS]
    assert report["context"]["scope"] == {
        "model_calls": 0, "training_steps": 0, "random_samples": 0,
        "arbitrary_code_execution": 0, "candidate_origin": "hand-authored fixture",
    }
    fixture = json.loads((LAB / "fixtures.json").read_text(encoding="utf-8"))
    reconstructed = evaluate(fixture, new_state())
    assert report["results"] == reconstructed
    assert json.loads((output / "context.json").read_text(encoding="utf-8")) == report["context"]
    print(json.dumps({"status": "pass", "scope": "identity checks and diagnostic replay, not independent mathematical proof",
                      "replayed_cases": reconstructed["calls_completed"],
                      "verification_tool": identity(Path(__file__)),
                      "report": identity(report_path)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
