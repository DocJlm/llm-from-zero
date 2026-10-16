"""Verify frozen B01-B15 against an independent event implementation."""
import argparse
import copy
import hashlib
import json
import platform
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

from playback_events import validate_input, simulate, producer_metrics, overlap_arithmetic

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def write_json(path, data):
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"))


def runtime_input(scenario):
    return copy.deepcopy({key: scenario[key] for key in ("config", "events")})


def audit_trace(result):
    """Check conserved quantities and physical ranges, not implementation flags."""
    cfg = result["config"]
    generations = {g["generation"]: g for g in result["generations"]}
    blocks = result["device_blocks"]
    checks = 0
    last_device_end, positions = 0, {}
    for block in blocks:
        g = block["generation"]
        n = block["end_sample"] - block["start_sample"]
        assert 0 < n <= 480 and n % 24 == 0
        assert n == block["valid_samples"] == (block["valid_end_ms"] - block["wall_start_ms"]) * 24
        assert block["device_padding_samples"] + n == 480
        assert block["wall_start_ms"] % 20 == 0
        assert block["occupied_until_ms"] == block["wall_start_ms"] + 20 <= cfg["horizon_ms"]
        assert block["wall_start_ms"] >= last_device_end
        last_device_end = block["occupied_until_ms"]
        assert block["start_sample"] == positions.get(g, 0)
        positions[g] = block["end_sample"]
        accepted = {c["seq"]: c for c in generations[g]["accepted_chunks"]}
        source_position = block["start_sample"]
        for part in block["portions"]:
            chunk = accepted[part["seq"]]
            assert chunk["generation"] == g
            assert part["start_sample"] == source_position
            assert chunk["start_sample"] <= part["start_sample"] < part["end_sample"] <= chunk["end_sample"]
            assert chunk["at_ms"] <= block["wall_start_ms"]
            source_position = part["end_sample"]
        assert source_position == block["end_sample"]
        checks += 1
    for item in result["event_trace"] + result["tick_trace"]:
        for snapshot in (item["before"], item["after"]):
            now, device = snapshot["at_ms"], snapshot["device"]
            for state in snapshot["generations"]:
                queued = sum(c["end_sample"] - c["cursor"] for c in state["pending"])
                assert queued == state["queued_samples"]
                assert 0 <= state["contiguous_samples"] <= queued <= cfg["capacity_samples"]
                assert state["played_samples"] <= state["committed_samples"]
                assert state["accepted_samples"] == (
                    state["committed_samples"] + queued + state["discarded_application_samples"])
                remaining = (device["remaining_valid_samples"]
                             if device is not None and device["generation"] == state["generation"] else 0)
                assert state["committed_samples"] - state["played_samples"] == remaining
                if device is not None:
                    assert remaining == (max(0, device["valid_end_ms"] - now) * 24
                                         if device["generation"] == state["generation"] else 0)
                checks += 1
    for g, observed in generations.items():
        owned = [b for b in blocks if b["generation"] == g]
        n = sum(b["valid_samples"] for b in owned)
        assert observed["played_samples"] == observed["committed_samples"] == n
        assert observed["accepted_samples"] == (
            n + observed["pending_final_samples"] + observed["discarded_application_samples"])
        assert observed["device_padding_samples"] == sum(b["device_padding_samples"] for b in owned)
        assert observed["first_valid_start_ms"] == (owned[0]["wall_start_ms"] if owned else None)
        assert observed["last_valid_end_ms"] == (owned[-1]["valid_end_ms"] if owned else None)
        if observed["cancelled_at_ms"] is not None:
            cancel = observed["cancelled_at_ms"]
            before = sum(max(0, min(b["valid_end_ms"], cancel) - b["wall_start_ms"]) * 24
                         for b in owned if b["wall_start_ms"] < cancel)
            residual = sum(max(0, b["valid_end_ms"] - max(b["wall_start_ms"], cancel)) * 24
                           for b in owned if b["valid_end_ms"] > cancel)
            assert before == observed["played_before_cancel_samples"]
            assert residual == observed["residual_after_cancel_samples"]
            assert all(b["wall_start_ms"] < cancel for b in owned)
        categories = ("closed_stall", "terminal_wait", "wait_before_cancel", "open_starvation", "wait_before_failure")
        classified = []
        for kind in categories:
            intervals = observed[kind + "_intervals_ms"]
            assert observed[kind + "_ms"] == sum(b - a for a, b in intervals)
            classified.extend(intervals)
        assert sorted(classified) == observed["raw_starvation_intervals_ms"]
        if observed["status"] in ("complete", "complete_empty"):
            close = observed["declared_close"]
            assert n == close["total_samples"] and observed["missing_sequences"] == []
            expected_end = max(close["at_ms"], observed["last_valid_end_ms"] or close["at_ms"])
            assert observed["completed_at_ms"] == expected_end
        checks += 1
    return {"audited_device_blocks": len(blocks), "conservation_and_range_checks": checks}


def run(output):
    if not __debug__:
        raise ValueError("Run without Python optimization; assertions are part of the probe")
    output = output.resolve()
    if not output.is_relative_to(ROOT) or output.exists():
        raise ValueError("Choose a new output directory inside this repository")
    receipt_path = ROOT / "research/speech-generation-playback-spec-acceptance-v1.json"
    receipt = json.loads(receipt_path.read_text("utf-8"))
    frozen_paths = {"labs/106-speech-generation/PLAYBACK_EVENTS_SPEC_V1.md",
                    "labs/106-speech-generation/playback-events-inputs-v1.json"}
    frozen = receipt["files"]
    if (len(frozen) != 2 or {t["path"] for t in frozen} != frozen_paths
            or any(identity(ROOT / t["path"]) != t for t in frozen)):
        raise ValueError("Specification/input differs from the preexecution receipt")
    input_path = HERE / "playback-events-inputs-v1.json"
    inputs = json.loads(input_path.read_text("utf-8"))
    if inputs["actual_results"] is not None:
        raise ValueError("Authored inputs must keep actual_results null")
    scenarios = inputs["primary_scenarios"] + inputs["variants"]
    for scenario in scenarios:
        validate_input(runtime_input(scenario))
    output.mkdir(parents=True, exist_ok=False)
    (output / "authored-inputs.json").write_bytes(input_path.read_bytes())
    checks, traces = [], {}

    def check(group, expected, function):
        record = {"id": group, "expected": expected, "passed": False, "observed": {}}
        checks.append(record)
        try:
            function(record["observed"])
            record["passed"] = True
        except Exception as exc:
            record.update(error=repr(exc), traceback=traceback.format_exc())

    def b01(out):
        scenario = inputs["primary_scenarios"][0]
        metrics = producer_metrics(scenario["reference"][0], scenario["events"])
        observed = {"content_ms": metrics["planned_content_ms"],
                    **{k: metrics[k] for k in ("compute_ms", "compute_RTF", "producer_wall_RTF",
                                               "last_pcm_ready_ms", "all_PCM_ready_ratio")}}
        out["metrics"] = observed
        assert observed == scenario["clock_expectations"]
        # A missing stream cannot be advertised as having all PCM ready.
        missing = next(s for s in scenarios if s["id"] == "P08")
        out["missing_stream_metrics"] = producer_metrics(missing["reference"][0], missing["events"])
        assert out["missing_stream_metrics"]["all_PCM_ready_ratio"] is None
        empty = next(s for s in scenarios if s["id"] == "P10")
        out["empty_stream_metrics"] = producer_metrics(empty["reference"][0], empty["events"])
        assert all(out["empty_stream_metrics"][k] is None
                   for k in ("compute_RTF", "producer_wall_RTF", "all_PCM_ready_ratio"))
    check("B01", inputs["primary_scenarios"][0]["clock_expectations"], b01)

    def replay_group(group, out):
        out["scenarios"] = []
        for scenario in [s for s in scenarios if s["group"] == group]:
            item = {"id": scenario["id"], "passed": False, "expected": scenario["expected"]}
            out["scenarios"].append(item)
            try:
                result = simulate(runtime_input(scenario))
                traces[scenario["id"]] = result
                generations = {g["generation"]: g for g in result["generations"]}
                # Save observed metrics before asserting equality, preserving a mismatch.
                item["actual"] = [{k: v for k, v in g.items() if k != "accepted_chunks"}
                                  for g in result["generations"]]
                item["audit"] = audit_trace(result)
                for expected in scenario["expected"]:
                    actual = generations[expected["generation"]]
                    for key, value in expected.items():
                        assert actual[key] == value, (scenario["id"], key, actual[key], value)
                    assert actual["content_spans_ms"] == scenario["content_spans_ms"][str(expected["generation"])]
                if "last_device_occupied_until_ms" in scenario:
                    assert result["device_blocks"][-1]["occupied_until_ms"] == scenario["last_device_occupied_until_ms"]
                if "expected_chunk_order" in scenario:
                    order = []
                    for block in result["device_blocks"]:
                        for portion in block["portions"]:
                            if not order or order[-1] != portion["seq"]:
                                order.append(portion["seq"])
                    assert order == scenario["expected_chunk_order"]
                if "expected_overflow_event_index" in scenario:
                    events_by_index = {e["input_index"]: e for e in result["event_trace"]}
                    assert events_by_index[scenario["expected_overflow_event_index"]]["reason"] == "overflow_backpressure_required"
                    assert events_by_index[scenario["expected_retry_event_index"]]["reason"] == "accepted_PCM"
                item["coverage"] = [
                    {"generation": ref["generation"], "planned_samples": ref["planned_samples"],
                     "accepted_samples": generations[ref["generation"]]["accepted_samples"],
                     "played_samples": generations[ref["generation"]]["played_samples"],
                     "status": generations[ref["generation"]]["status"]}
                    for ref in scenario["reference"]]
                item["passed"] = True
            except Exception as exc:
                item.update(error=repr(exc), traceback=traceback.format_exc())
        assert out["scenarios"] and all(s["passed"] for s in out["scenarios"]), "Scenario failure preserved in observed"

    for i in range(2, 14):
        group = f"B{i:02d}"
        names = [s["id"] for s in scenarios if s["group"] == group]
        check(group, {"scenarios": names, "oracle": "frozen hand-authored expected fields and content spans"},
              lambda out, g=group: replay_group(g, out))

    def b14(out):
        base = runtime_input(next(s for s in scenarios if s["id"] == inputs["rejection_base"]))
        out["cases"] = []
        for mutation in inputs["rejection_cases"]:
            changed = copy.deepcopy(base)
            path = mutation["replace_path"]
            if path:
                target = changed
                for part in path[:-1]:
                    target = target[part]
                target[path[-1]] = copy.deepcopy(mutation["value"])
            else:
                changed = copy.deepcopy(mutation["value"])
            item = {"mutation": mutation, "rejected": False}
            out["cases"].append(item)
            try:
                validate_input(changed)
            except ValueError as exc:
                item.update(rejected=True, exception_type=type(exc).__name__, message=str(exc))
        out["rejection_calls"] = len(out["cases"])
        out["rejected"] = sum(c["rejected"] for c in out["cases"])
        assert out["rejection_calls"] == out["rejected"] == 24
    check("B14", "24 explicit structural mutations reject with ValueError without file writes", b14)

    def b15(out):
        material = inputs["overlap_arithmetic"]
        overlap = material["left_range"][1] - material["right_range"][0]
        actual = overlap_arithmetic(material["left"], material["right"], overlap,
                                    material["left_weights"], material["right_weights"])
        out["actual"] = actual
        assert actual["naive"] == material["expected_naive"]
        assert actual["owned_crop"] == material["expected_owned_crop"] == material["reference"]
        assert actual["weighted"] == material["expected_normalized_overlap"] == material["reference"]
        assert actual["unweighted_overlap"] == material["expected_unweighted_overlap"]
        out["lengths"] = {"naive": len(actual["naive"]), "owned": len(actual["owned_crop"]),
                          "weighted": len(actual["weighted"])}
        assert out["lengths"] == {"naive": 10, "owned": 8, "weighted": 8}
    check("B15", inputs["overlap_arithmetic"], b15)

    write_json(output / "traces.json", traces)
    report = {
        "kind": "author_playback_events_not_real_audio_or_latency",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "environment": {"python": platform.python_version(), "dependencies": "standard library only",
                        "simulation_clock": "integer ms,24 samples/ms; no wall-clock input or sleep",
                        "optimization": sys.flags.optimize},
        "preexecution_receipt": identity(receipt_path), "frozen_inputs": frozen,
        "implementation": [identity(HERE / "playback_events.py"), identity(Path(__file__))],
        "checks": checks, "passed": sum(c["passed"] for c in checks), "total": len(checks),
        "scenario_traces_saved": len(traces),
        "artifacts": [identity(output / "authored-inputs.json"), identity(output / "traces.json")],
        "not_run": ["audio generation", "codec", "model", "network timing", "browser", "audio device",
                    "wall-clock simulation", "listening", "GPU", "cloud service"],
    }
    write_json(output / "report.json", report)
    print(json.dumps({"passed": report["passed"], "total": report["total"],
                      "scenario_traces_saved": len(traces), "report": identity(output / "report.json")}))
    return report["passed"] == report["total"] == 15 and len(traces) == 14


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.output) else 1)
