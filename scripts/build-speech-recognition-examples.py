"""Export frozen Lab105 evidence; never import or rerun the experiment modules."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/105-speech-recognition/results"
OUT = ROOT / "docs/.vitepress/theme/data/speech-recognition-examples.json"
used = {}


def identity(p):
    b = p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(), bytes=len(b),
                sha256=hashlib.sha256(b).hexdigest())


def read(p):
    used[p.relative_to(ROOT).as_posix()] = identity(p)
    return json.loads(p.read_text("utf-8"))


def verify(entry):
    actual = identity(ROOT / entry["path"])
    assert all(actual[k] == entry[k] for k in ("bytes", "sha256")), entry["path"]


def main():
    reports = {}
    frozen = {
        "ctc-v1": "b0218294b4902e365d6544292b426b9c0aa51954c4bbdce2bce2655f2f314f2e",
        "whisper-control-v2": "ddcbfaffc97389b3f75d274c2659cb544524cc88659b27f0089b4d88453e13c9",
        "transcript-metrics-v1": "38236d8eb0edf8c631eb87710d4fc02e9d5c745956a6d6aab49310adc7ef8916",
    }
    # The acceptance receipts bind B1/A2 as well as mutable maintenance prose.
    for name in ["asr-decoding-rules-acceptance-v1.json"]:
        receipt = read(ROOT / "research" / name)
        for e in receipt["files"]:
            if e["path"].startswith("labs/105-speech-recognition/") and e["path"].endswith("/report.json"):
                verify(e)
    for folder in ["ctc-v1", "ctc-decoding-v1", "whisper-rules-v1",
                   "whisper-control-v2", "transcript-metrics-v1"]:
        p = LAB / folder / "report.json"
        report = read(p)
        if folder in frozen:
            assert identity(p)["sha256"] == frozen[folder]
        for entry in report["artifacts"]:
            verify(entry)
        reports[folder] = report
    checks = lambda folder: {c["id"]: c["observed"] for c in reports[folder]["checks"]}
    ctc = read(LAB / "ctc-v1/authored-inputs.json")
    dc = read(LAB / "ctc-decoding-v1/authored-inputs.json")
    traces = read(LAB / "ctc-decoding-v1/prefix-traces.json")
    rules = checks("whisper-rules-v1")
    controls = read(LAB / "whisper-control-v2/control-traces.json")
    pairs = read(LAB / "transcript-metrics-v1/pair-comparisons.json")
    corpora = read(LAB / "transcript-metrics-v1/corpus-reports.json")
    selected = {}
    for key in ["first_success", "last_success", "explicit_failure_E", "actual_empty_E"]:
        item = corpora[key]
        selected[key] = {k: item[k] for k in ["selection_policy", "all_attempts", "scored_subset",
                        "coverage", "complete_manifest", "full_manifest_score"]}
        selected[key]["rows"] = [{k: row[k] for k in ["id", "reference", "state",
                                     "selected_attempt", "hypothesis"]} for row in item["rows"]]
    output = {
        "scope": "author_inputs_and_saved_offline_results_not_acoustic_model_measurements",
        "ctc": {"probabilities": ctc["P"], "paths": read(LAB / "ctc-v1/enumerated-paths.json"),
                "checks": {k: checks("ctc-v1")[k] for k in ["C01", "C03", "C05", "C06"]}},
        "search": {
            "greedy_misses": {"probabilities": dc["old_two_step"], "traces": {
                "beam1": traces["two_step_beam1"], "beam2": traces["two_step_beam2"]}},
            "beam1_differs": {"probabilities": dc["new_beam1_contrast"], "traces": {
                "beam1": traces["different_beam1"], "full": traces["different_full"]}}},
        "tokens": {"roundtrips": read(LAB / "whisper-rules-v1/tokenizer-roundtrips.json"),
                   "specials": rules["W01"], "timestamps": rules["W03"]},
        "controls": {c["id"]: c for c in controls if c["id"] in
                     ["L01", "L06", "L07", "L08", "L09", "L12a", "L15"]},
        "pairs": pairs["pairs"],
        "over100": pairs["over100percent_example"],
        "corpora": selected,
        "sources": list(used.values()),
    }
    OUT.write_text(json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8")
    receipt = {"kind": "frozen_Lab105_UI_export", "sources": list(used.values()),
               "output": identity(OUT), "script": identity(Path(__file__)),
               "experiment_rerun": False, "model_execution": False}
    (ROOT / "research/asr-interaction-source-v1.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(json.dumps({"output": identity(OUT), "sources": len(used)}, ensure_ascii=True))


if __name__ == "__main__":
    main()
