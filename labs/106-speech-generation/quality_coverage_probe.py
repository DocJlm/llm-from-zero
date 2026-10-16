"""Run the predeclared C checks once into a new directory; preserve failures."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import platform
import sys
import traceback

from quality_coverage import analyze


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def identity(path):
    path = path.resolve()
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def write_json(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def expect(actual, expected, path="result"):
    """Compare every frozen expected field; actual diagnostics may add fields."""
    if type(expected) is dict:
        assert type(actual) is dict, (path, "object required")
        for key, value in expected.items():
            assert key in actual, (path, key, "missing")
            expect(actual[key], value, path + "." + key)
    else:
        assert type(actual) is type(expected) and actual == expected, (path, actual, expected)


def edit_distance(left, right):
    """Independent tiny DP: used only to verify the authored edit-count totals."""
    previous = list(range(len(right) + 1))
    for i, token in enumerate(left, 1):
        current = [i]
        for j, other in enumerate(right, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1,
                               previous[j - 1] + (token != other)))
        previous = current
    return previous[-1]


def mutate(payload, name):
    changed = deepcopy(payload)
    def row(material, system):
        return next(r for r in changed["runs"]
                    if (r["material_id"], r["system"], r["attempt"]) == (material, system, 1))
    if name == "duplicate_material":
        changed["materials"].append(deepcopy(changed["materials"][0]))
    elif name == "duplicate_system":
        changed["systems"].append("A")
    elif name == "duplicate_run_key":
        changed["runs"].append(deepcopy(changed["runs"][0]))
    elif name == "unknown_run_system":
        changed["runs"][0]["system"] = "Z"
    elif name == "unknown_run_material":
        changed["runs"][0]["material_id"] = "MX"
    elif name == "invalid_attempt":
        changed["runs"][0]["attempt"] = 0
    elif name == "unknown_status":
        changed["runs"][0]["status"] = "success"
    elif name == "no_start_with_audio":
        row("M09", "A")["produced_audio"] = True
    elif name == "complete_without_audio":
        changed["runs"][0]["produced_audio"] = False
    elif name == "unknown_payload_field":
        changed["surprise"] = 1
    elif name == "unknown_rating_slot":
        changed["ratings"][0]["slot_id"] = "unknown"
    elif name == "duplicate_rating_slot":
        changed["ratings"].append(deepcopy(changed["ratings"][0]))
    elif name == "boolean_score":
        changed["ratings"][0]["score"] = True
    elif name == "score_below_scale":
        changed["ratings"][0]["score"] = 0
    elif name == "nonfinite_score":
        changed["ratings"][0]["score"] = float("nan")
    elif name == "rating_noncomplete":
        row("M01", "A").update(status="error", produced_audio=False)
    elif name == "duplicate_plan_semantic_key":
        duplicate = deepcopy(changed["rating_plan"][0])
        duplicate["slot_id"] = "different-slot-same-assignment"
        changed["rating_plan"].append(duplicate)
    elif name == "unknown_preference":
        changed["preferences"][0]["choice"] = "both"
    elif name == "negative_edit_count":
        changed["word_error_counts"][0]["S"] = -1
    elif name == "empty_reference_substitution":
        changed["word_error_counts"][2]["S"] = 1
    elif name == "negative_first_audio":
        changed["latency_cases"][0]["ttfa_ms"] = -1
    elif name == "error_with_first_audio":
        changed["latency_cases"][4]["ttfa_ms"] = 10
    elif name == "annotation_outside_duration":
        changed["annotation_case"]["annotations"][0]["end_ms"] = 1001
    elif name == "unknown_word":
        changed["annotation_case"]["annotations"][0]["word_id"] = "w9"
    elif name == "invalid_severity":
        changed["annotation_case"]["annotations"][0]["severity"] = 4
    elif name == "expected_channel":
        changed["expected"] = {}
    else:
        raise AssertionError("Unimplemented declared mutation: " + name)
    return changed


def run(output):
    if not __debug__:
        raise ValueError("Run without Python optimization")
    output = output.resolve()
    if not output.is_relative_to(ROOT) or output.exists():
        raise ValueError("Choose a new output directory inside this repository")
    receipt_path = ROOT / "research/speech-generation-quality-spec-acceptance-v1.json"
    receipt = json.loads(receipt_path.read_text("utf-8"))
    frozen = [receipt["C"]["spec"], receipt["C"]["inputs"]]
    for tag in frozen:
        if identity(ROOT / tag["path"]) != tag:
            raise ValueError("Frozen specification or input differs from preexecution receipt")
    input_path = ROOT / receipt["C"]["inputs"]["path"]
    input_bytes = input_path.read_bytes()
    source = json.loads(input_bytes.decode("utf-8"))
    if (set(source) != {"schema_version", "kind", "actual_results", "payload", "checks", "invalid_cases"}
            or source["schema_version"] != 1
            or source["kind"] != "author_constructed_records_not_measurements"
            or source["actual_results"] is not None):
        raise ValueError("Frozen input envelope changed")
    assert [c["id"] for c in source["checks"]] == [f"C{i:02d}" for i in range(1, 13)]
    assert len(source["invalid_cases"]) == 26
    output.mkdir(parents=True, exist_ok=False)
    (output / "authored-inputs.json").write_bytes(input_bytes)
    payload = source["payload"]
    untouched = deepcopy(payload)
    saved = {"primary": None, "preference_order_swapped": None, "empty": None}
    primary_error = None
    try:
        saved["primary"] = analyze(payload)
        assert payload == untouched, "analyze mutated its input"
    except Exception as exc:
        primary_error = {"error": repr(exc), "traceback": traceback.format_exc()}
    results = []
    for case in source["checks"]:
        record = {"id": case["id"], "topic": case["topic"],
                  "expected": case["expected"], "passed": False}
        results.append(record)
        try:
            cid = case["id"]
            if cid not in {"C11", "C12"} and primary_error:
                raise AssertionError(primary_error)
            result = saved["primary"]
            if cid == "C01":
                actual = result["registry"]
                # Blueprint join is audited independently of the aggregate counters.
                keys = [(r["material_id"], r["system"]) for r in result["records"]["primary_slots"]]
                expected_keys = {(m["id"], s) for m in payload["materials"] for s in payload["systems"]}
                assert len(keys) == len(set(keys)) and set(keys) == expected_keys
            elif cid == "C02":
                actual = result["first_tts"]
                assert sum(s["planned"] for s in actual["strata"].values()) == actual["planned"]
                assert sum(s["complete"] for s in actual["strata"].values()) == actual["complete"]
                for entry in [actual, *actual["per_system"].values(), *actual["strata"].values()]:
                    assert sum(entry["statuses"].values()) == entry["planned"]
            elif cid == "C03":
                actual = result["retry_policy"]
                for selected in result["records"]["selected_tts_attempts"]:
                    declared = [r for r in payload["runs"] if
                                (r["material_id"], r["system"]) == (selected["material_id"], selected["system"])]
                    assert selected["attempts"] == sorted(declared, key=lambda r: r["attempt"])
                    if selected["chosen_attempt"] is not None:
                        assert any(r["attempt"] == selected["chosen_attempt"] and r["status"] == "complete"
                                   for r in declared)
            elif cid == "C04":
                actual = result["ratings"]
                for system, details in actual.items():
                    assert sum(details["histogram"].values()) == details["rows"]
                    assert sum(int(k) * v for k, v in details["histogram"].items()) == details["total_score"]
                    assert details["coverage"]["rated_primary_outputs"] == 2
                    assert details["coverage"]["primary_complete_outputs"] == 8
                    assert details["coverage"]["all_complete_outputs"] == 9
            elif cid == "C05":
                actual = result["paired"]
                raw_slots = {r["slot_id"]: r for r in payload["rating_plan"]}
                raw_scores = {r["slot_id"]: r["score"] for r in payload["ratings"]}
                for p in result["records"]["paired_ratings"]:
                    left, right = raw_slots[p["A_slot"]], raw_slots[p["B_slot"]]
                    assert all(left[k] == right[k] for k in ("material_id", "listener_id", "question_id", "attempt"))
                    assert p["difference"] == raw_scores[p["B_slot"]] - raw_scores[p["A_slot"]]
            elif cid == "C06":
                actual = {**result["missing"], **result["missing"]["per_system"]}
                for system in ("A", "B"):
                    b = actual[system]
                    assert b["planned"] == b["observed"] + b["missing"] + b["unavailable"]
                    assert Fraction(b["bounds"][0]) <= Fraction(b["bounds"][1])
            elif cid == "C07":
                altered = deepcopy(payload)
                for p in altered["preferences"]:
                    p["order"].reverse()
                saved["preference_order_swapped"] = analyze(altered)
                assert saved["preference_order_swapped"]["preferences"] == result["preferences"]
                actual = {**result["preferences"], "order_swap_preserves_aggregate": True}
            elif cid == "C08":
                actual = result["word_errors"]
                independent = []
                for row in payload["word_error_counts"]:
                    distance = edit_distance(row["reference_tokens"], row["hypothesis_tokens"])
                    assert distance == row["S"] + row["D"] + row["I"]
                    independent.append({"id": row["id"], "minimum_edit_distance": distance})
                record["independent_edit_totals"] = independent
            elif cid == "C09":
                actual = result["latency"]
                assert actual["planned"] == actual["with_first_audio"] + actual["no_audio"]
                # Count order statistics rather than reusing the module's rank routine.
                observed = [r["ttfa_ms"] for r in payload["latency_cases"] if r["ttfa_ms"] is not None]
                for field, q in (("all_audible_p50_ms", Fraction(1, 2)), ("all_audible_p95_ms", Fraction(19, 20))):
                    value = actual[field]
                    assert sum(v < value for v in observed) < q * len(observed)
                    assert sum(v <= value for v in observed) >= q * len(observed)
            elif cid == "C10":
                actual = result["annotations"]
                raw_annotations = payload["annotation_case"]["annotations"]
                occupied = {t for r in raw_annotations for t in range(r["start_ms"], r["end_ms"])}
                merged = {t for start, end in actual["union_ms"] for t in range(start, end)}
                assert occupied == merged and len(occupied) == actual["union_duration_ms"]
                assert sum(actual["max_severity_words"].values()) == actual["error_words"]
            elif cid == "C11":
                empty = deepcopy(payload)
                for key in ("materials", "runs", "rating_plan", "ratings", "preferences", "word_error_counts", "latency_cases"):
                    empty[key] = []
                empty["annotation_case"]["reviewed_word_ids"] = []
                empty["annotation_case"]["annotations"] = []
                saved["empty"] = analyze(empty)
                e = saved["empty"]
                for system in payload["systems"]:
                    assert e["ratings"][system]["row_mean"] is None
                    assert e["ratings"][system]["item_mean"] is None
                    assert e["missing"]["per_system"][system]["bounds"] is None
                assert all(e["preferences"][k] is None for k in
                           ("B_over_available", "B_over_decisive", "B_plus_half_tie_over_available"))
                assert all(e["latency"][k] is None for k in
                           ("all_audible_p50_ms", "all_audible_p95_ms", "complete_p50_ms", "complete_p95_ms"))
                actual = {
                    "primary_planned": e["registry"]["primary_planned"],
                    "tts_planned": e["first_tts"]["planned"], "tts_coverage": e["first_tts"]["ratio"],
                    "rating_means": e["ratings"]["A"]["row_mean"], "paired_mean": e["paired"]["pair_mean"],
                    "missing_bounds": e["missing"]["difference_B_minus_A_bounds"],
                    "preference_ratios": e["preferences"]["B_over_available"],
                    "WER": e["word_errors"]["pooled"], "TTFA_quantiles": e["latency"]["all_audible_p50_ms"],
                    "word_error_fraction": e["annotations"]["word_error_fraction"],
                    "annotation_union_ms": e["annotations"]["union_duration_ms"],
                    "annotation_union_fraction": e["annotations"]["union_fraction"],
                }
            elif cid == "C12":
                rejections = []
                for mutation in source["invalid_cases"]:
                    item = {"mutation": mutation, "rejected": False}
                    rejections.append(item)
                    try:
                        analyze(mutate(payload, mutation["name"]))
                    except ValueError as exc:
                        item.update(rejected=True, exception_type=type(exc).__name__, message=str(exc))
                    except Exception as exc:
                        item.update(exception_type=type(exc).__name__, message=str(exc))
                record["rejections"] = rejections
                assert len(rejections) == sum(r["rejected"] for r in rejections) == 26
                actual = {"exception": "ValueError", "cases": len(rejections)}
            else:
                raise AssertionError("Unknown declared check")
            record["observed"] = actual
            expect(actual, case["expected"], cid)
            record["passed"] = True
        except Exception as exc:
            record.update(error=repr(exc), traceback=traceback.format_exc())
    assert payload == untouched, "probe modified primary inputs"
    write_json(output / "normalized-records.json", saved)
    report = {
        "kind": "authored_quality_coverage_not_model_or_listener_results",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "environment": {"python": platform.python_version(), "dependencies": "standard library only",
                        "optimization": sys.flags.optimize, "ratios": "exact Fraction strings; null for zero denominator"},
        "preexecution_receipt": identity(receipt_path), "frozen_inputs": frozen,
        "implementation": [identity(HERE / "quality_coverage.py"), identity(Path(__file__))],
        "primary_analysis_error": primary_error, "checks": results,
        "passed": sum(c["passed"] for c in results), "total": len(results),
        "artifacts": [identity(output / "authored-inputs.json"), identity(output / "normalized-records.json")],
        "not_run": ["speech generation", "ASR", "speaker model", "human listeners", "audio device",
                    "A1/A2/B reruns", "upstream code", "GPU", "cloud services"],
    }
    write_json(output / "report.json", report)
    print(json.dumps({"passed": report["passed"], "total": report["total"],
                      "report": identity(output / "report.json")}))
    return report["passed"] == report["total"] == 12


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.output) else 1)
