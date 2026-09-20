"""Run the fixed CPU timing/diagnostic workload once, in a NEW output directory.

This file is statically reviewed before its first execution. There is no search,
autorange, fallback profiler mode, extra validation forward, or external pickle.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import sys
import time
import traceback
from trace_export import ascii_temp_root, export_native_trace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIG_SHA = "59093ef303a0220332bffc1a3b4ccf84825889b96ef87f79ecbb9f01bfff261d"
DESIGN_PATH = ROOT / "research/reading/training-systems-profiler-design.md"
DESIGN_SHA = "f266cbe03893bda73967f6a497e9b4562156f6c9959542904acaa43e9c46793e"
DECODER_PATH = ROOT / "labs/28-transformer-block/decoder.py"
DECODER_SHA = "446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1"
PHASE_LENGTHS = {"explicit_warmup": 3, "timed": 10,
                 "profiler_warmup": 1, "profiler_active": 1}
LABELS = ("update", "zero_grad", "forward", "loss", "backward", "optimizer")


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def source_identities():
    return [identity(path) for path in
            (HERE / "config.json", HERE / "workload.py", HERE / "run_lab.py", HERE / "trace_export.py",
             DECODER_PATH, DESIGN_PATH)]


def write_json(path, value):
    """Only called outside the timed update. Preserve completed in-memory work."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                    allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def quantile(values, p):
    ordered = sorted(values)
    position = p * (len(ordered) - 1)
    lower = math.floor(position)
    upper = math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def timing_summary(samples_ns, targets_per_update):
    if not samples_ns or any(type(n) is not int or n <= 0 for n in samples_ns):
        raise ValueError("expected nonempty positive integer nanoseconds")
    rates = [targets_per_update * 1e9 / n for n in samples_ns]
    return {"count": len(samples_ns), "min_ns": min(samples_ns),
            "max_ns": max(samples_ns), "median_ns": quantile(samples_ns, 0.5),
            "q1_ns": quantile(samples_ns, 0.25), "q3_ns": quantile(samples_ns, 0.75),
            "iqr_ns": quantile(samples_ns, 0.75) - quantile(samples_ns, 0.25),
            "total_ns": sum(samples_ns), "valid_targets": len(samples_ns) * targets_per_update,
            "combined_targets_per_second": len(samples_ns) * targets_per_update * 1e9 / sum(samples_ns),
            "median_step_targets_per_second": quantile(rates, 0.5),
            "executed_positions_equal_valid_targets": True}


def actual_counts(shapes):
    counts = {operation: {field: sum(s["counts"][phase][operation][field]
                                     for s in shapes.values() for phase in PHASE_LENGTHS)
                           for field in ("attempted", "completed")}
              for operation in ("update", "forward", "loss", "backward", "optimizer")}
    for field in ("attempted", "completed"):
        counts[f"forward_{field}_target_presentations"] = sum(
            s["targets_per_update"] * s["counts"][phase]["forward"][field]
            for s in shapes.values() for phase in PHASE_LENGTHS)
    return counts


def save_state(torch, output, relative, state, record):
    path = output / relative
    with path.open("xb") as handle:
        torch.save(state, handle)
    data = path.read_bytes()
    entry = {"file": relative, "bytes": len(data),
             "sha256": hashlib.sha256(data).hexdigest()}
    record[relative] = entry
    return entry


def load_own_state(torch, output, relative, record):
    """No user-supplied checkpoint input; only files created in THIS invocation."""
    expected = record[relative]
    path = output / relative
    data = path.read_bytes()
    if len(data) != expected["bytes"] or hashlib.sha256(data).hexdigest() != expected["sha256"]:
        raise ValueError("internally produced checkpoint identity changed")
    return torch.load(path, map_location="cpu", weights_only=True)


def cpu_type(value):
    return getattr(value, "name", str(value))


def collect_diagnostic(profiler, output, label, diagnostic, progress):
    diagnostic["callbacks"] += 1
    if diagnostic["callbacks"] != 1:
        raise ValueError("unexpected extra profiling cycle")
    progress["stage"] = "export_chrome_trace"
    trace_path = output / f"{label}/trace.json"
    if trace_path.exists():
        raise FileExistsError(trace_path)
    diagnostic["trace_export"] = export_native_trace(profiler, trace_path)
    diagnostic["trace_file"] = trace_path.relative_to(output).as_posix()
    progress["stage"] = "collect_events"
    events = profiler.events()
    indices = {id(event): i for i, event in enumerate(events)}
    # Append each row directly to the shared result: a later exception retains it.
    for i, event in enumerate(events):
        diagnostic["events"].append({
            "index": i, "kineto_id": event.id, "key": event.key,
            "device_type": cpu_type(event.device_type), "thread": event.thread,
            "node_id": event.node_id, "is_async": event.is_async,
            "is_user_annotation": event.is_user_annotation,
            "is_legacy": event.is_legacy,
            "input_shapes": event.input_shapes, "count": event.count,
            "start_us": event.time_range.start, "end_us": event.time_range.end,
            "cpu_time_total_us": event.cpu_time_total,
            "self_cpu_time_total_us": event.self_cpu_time_total,
            "cpu_time_avg_us": event.cpu_time,
            "cpu_memory_usage_bytes": event.cpu_memory_usage,
            "self_cpu_memory_usage_bytes": event.self_cpu_memory_usage,
            "flops": event.flops,
            "cpu_parent_index": indices.get(id(event.cpu_parent)),
            "cpu_child_indices": [indices[id(child)] for child in event.cpu_children],
        })
    progress["stage"] = "collect_aggregates"
    aggregates = profiler.key_averages(group_by_input_shape=True)
    for event in sorted(aggregates, key=lambda e: e.self_cpu_time_total, reverse=True):
        diagnostic["aggregates"].append({
            "key": event.key, "input_shapes": event.input_shapes,
            "device_type": cpu_type(event.device_type), "count": event.count,
            "node_id": event.node_id, "is_user_annotation": event.is_user_annotation,
            "is_legacy": event.is_legacy,
            "cpu_time_total_us": event.cpu_time_total,
            "self_cpu_time_total_us": event.self_cpu_time_total,
            "cpu_time_avg_us": event.cpu_time,
            "cpu_memory_usage_bytes": event.cpu_memory_usage,
            "self_cpu_memory_usage_bytes": event.self_cpu_memory_usage,
            "flops": event.flops,
        })
    diagnostic["collected"] = True


def self_interval_check(events):
    """Reconstruct one eligible interval from saved scalar event fields."""
    for parent in events:
        children = [events[i] for i in parent["cpu_child_indices"]]
        if (parent["device_type"] != "CPU" or parent["is_async"] or not children
                or any(c["device_type"] != "CPU" or c["is_async"]
                       or c["thread"] != parent["thread"] or c["node_id"] != parent["node_id"]
                       or c["cpu_parent_index"] != parent["index"]
                       or not parent["start_us"] <= c["start_us"] <= c["end_us"] <= parent["end_us"]
                       for c in children)):
            continue
        ordered = sorted(children, key=lambda c: c["start_us"])
        if any(a["end_us"] > b["start_us"] for a, b in zip(ordered, ordered[1:])):
            continue
        total = parent["end_us"] - parent["start_us"]
        child_sum = sum(c["end_us"] - c["start_us"] for c in children)
        calculated = total - child_sum
        ok = (abs(total - parent["cpu_time_total_us"]) <= 1e-6
              and abs(calculated - parent["self_cpu_time_total_us"]) <= 1e-6)
        return {"passed": ok, "parent_index": parent["index"], "key": parent["key"],
                "total_us": total, "direct_children_total_us": child_sum,
                "reconstructed_self_us": calculated,
                "reported_self_us": parent["self_cpu_time_total_us"], "absolute_tolerance_us": 1e-6}
    return {"passed": False, "reason": "no eligible synchronous same-thread CPU interval; not fabricated"}


def run_shape(torch, workload, decoder, config, sources, label, output, report, initial):
    directory = output / label
    directory.mkdir()
    torch.manual_seed(config["seed"])
    model, optimizer = workload.make_model(decoder, config)
    ids, targets = workload.make_batch(config["sequences"][label])
    shape = {"inputs": ids.tolist(), "targets": targets.tolist(),
             "input_shape": list(ids.shape), "targets_per_update": targets.numel(),
             "parameter_numel": sum(p.numel() for p in model.parameters()),
             "parameter_dtypes": sorted({str(p.dtype) for p in model.parameters()}),
             "parameter_devices": sorted({str(p.device) for p in model.parameters()}),
             "counts": {phase: workload.new_counts() for phase in PHASE_LENGTHS},
             "samples_ns": [], "summary": None, "states": {}, "state_checks": {},
             "diagnostic": {"callbacks": 0, "events": [], "aggregates": [],
                            "actions": [], "p_step_attempted": 0, "p_step_completed": 0,
                            "collected": False}, "timed_final_step": 0, "diagnostic_final_step": None}
    report["shapes"][label] = shape
    progress = report["current"]
    progress.update(shape=label, phase="initialization", stage="snapshot_S0")
    first = workload.snapshot(model, optimizer, ids, targets, 0, config, sources)
    if initial is None:
        initial = first
        save_state(torch, output, "initial-T4.pt", initial, report["initial_state_files"])
    initial_keys = ("model", "buffers", "gradients", "optimizer", "cpu_rng", "training")
    shape["initial_differences"] = [issue for key in initial_keys
                                     for issue in workload.differences(initial[key], first[key], key)]
    if shape["initial_differences"]:
        raise ValueError("shapes did not start from identical initial values")
    del first
    for ordinal in range(3):
        progress.update(phase="explicit_warmup", ordinal=ordinal + 1, model_step_before=ordinal)
        workload.update(model, optimizer, ids, targets, decoder.language_loss,
                        shape["counts"]["explicit_warmup"], progress)
    progress["stage"] = "save_S3"
    s3 = workload.snapshot(model, optimizer, ids, targets, 3, config, sources)
    save_state(torch, output, f"{label}/S3.pt", s3, shape["states"])
    for ordinal in range(10):
        progress.update(phase="timed", ordinal=ordinal + 1, model_step_before=3 + ordinal)
        begin = time.perf_counter_ns()
        workload.update(model, optimizer, ids, targets, decoder.language_loss,
                        shape["counts"]["timed"], progress)
        end = time.perf_counter_ns()
        shape["samples_ns"].append(end - begin)
        shape["timed_final_step"] = 4 + ordinal
        if ordinal == 1:
            progress["stage"] = "save_timed_S5_outside_timer"
            s5 = workload.snapshot(model, optimizer, ids, targets, 5, config, sources)
            save_state(torch, output, f"{label}/timed-S5.pt", s5, shape["states"])
    shape["summary"] = timing_summary(shape["samples_ns"], shape["targets_per_update"])
    progress.update(phase="restore", stage="load_own_S3")
    loaded_s3 = load_own_state(torch, output, f"{label}/S3.pt", shape["states"])
    shape["state_checks"]["S3_disk_roundtrip"] = workload.differences(s3, loaded_s3)
    # The timed branch's live S13 is discarded. Both branches begin from S3.
    del model, optimizer
    model, optimizer = workload.restore(decoder, loaded_s3, config, sources, ids, targets)
    restored = workload.snapshot(model, optimizer, ids, targets, 3, config, sources)
    shape["state_checks"]["S3_restored"] = workload.differences(s3, restored)
    if any(shape["state_checks"].values()):
        raise ValueError("exact S3 restoration failed")
    del restored, loaded_s3, s3
    diagnostic = shape["diagnostic"]
    options = config["profiler"]
    schedule = torch.profiler.schedule(**{k: options[k] for k in ("wait", "warmup", "active", "repeat")})
    def on_trace_ready(profiler):
        collect_diagnostic(profiler, output, label, diagnostic, progress)
    with torch.profiler.profile(
        activities=[torch.profiler.ProfilerActivity.CPU], schedule=schedule,
        record_shapes=options["record_shapes"], profile_memory=options["profile_memory"],
        with_flops=options["with_flops"], with_stack=options["with_stack"],
        with_modules=options["with_modules"], acc_events=options["acc_events"],
        on_trace_ready=on_trace_ready,
    ) as profiler:
        for ordinal, phase in enumerate(("profiler_warmup", "profiler_active")):
            progress.update(phase=phase, ordinal=1, model_step_before=3 + ordinal)
            diagnostic["actions"].append(profiler.current_action.name)
            workload.update(model, optimizer, ids, targets, decoder.language_loss,
                            shape["counts"][phase], progress, annotations=True)
            shape["diagnostic_final_step"] = 4 + ordinal
            progress["stage"] = "profiler_step"
            diagnostic["p_step_attempted"] += 1
            profiler.step()
            diagnostic["p_step_completed"] += 1
    progress.update(phase="compare", stage="save_diagnostic_S5")
    profiled_s5 = workload.snapshot(model, optimizer, ids, targets, 5, config, sources)
    save_state(torch, output, f"{label}/profiled-S5.pt", profiled_s5, shape["states"])
    disk_timed = load_own_state(torch, output, f"{label}/timed-S5.pt", shape["states"])
    disk_profiled = load_own_state(torch, output, f"{label}/profiled-S5.pt", shape["states"])
    shape["state_checks"]["timed_S5_disk_roundtrip"] = workload.differences(s5, disk_timed)
    shape["state_checks"]["profiled_S5_disk_roundtrip"] = workload.differences(profiled_s5, disk_profiled)
    shape["state_checks"]["S5_branches_equal"] = workload.differences(disk_timed, disk_profiled)
    if any(shape["state_checks"].values()):
        raise ValueError("S5 mismatch; results retained without additional updates")
    shape["self_interval"] = self_interval_check(diagnostic["events"])
    progress["stage"] = "shape_complete"
    report["actual_counts"] = actual_counts(report["shapes"])
    write_json(output / "report.json", report)
    return initial


def final_checks(config, report, output):
    """Eight bounded categories; read stored numbers/files, never rerun a model."""
    results = report["checks"]
    def add(name, passed, detail):
        results.append({"name": name, "passed": bool(passed), "detail": detail})
    shapes = report["shapes"]
    identity_ok = report["sources"] == source_identities() and list(shapes) == ["T4", "T8"]
    for label, length in (("T4", 4), ("T8", 8)):
        row = shapes[label]
        identity_ok &= (row["input_shape"] == [2, length] and row["targets_per_update"] == 2 * length
                        and row["inputs"] == [s[:-1] for s in config["sequences"][label]]
                        and row["targets"] == [s[1:] for s in config["sequences"][label]]
                        and row["parameter_dtypes"] == ["torch.float64"]
                        and row["parameter_devices"] == ["cpu"] and row["parameter_numel"] == 1936)
    add("identity_and_inputs", identity_ok, "fixed source bytes, configuration and shifted CPU inputs")
    actual = actual_counts(shapes)
    budget_ok = all(s["counts"][phase][op] == {"attempted": n, "completed": n}
                    for s in shapes.values() for phase, n in PHASE_LENGTHS.items()
                    for op in ("update", "forward", "loss", "backward", "optimizer"))
    budget_ok &= actual["forward_completed_target_presentations"] == 360
    add("budget_and_completion", budget_ok, actual)
    schedule_detail = {}
    for label, row in shapes.items():
        diagnostic = row["diagnostic"]
        trace = json.loads((output / diagnostic["trace_file"]).read_text(encoding="utf-8"))
        counts = {name: sum(e["key"] == name and e["is_user_annotation"] for e in diagnostic["events"])
                  for name in LABELS}
        trace_counts = {name: sum(e.get("name") == name and e.get("ph") == "X"
                                  for e in trace["traceEvents"]) for name in LABELS}
        schedule_detail[label] = {"actions": diagnostic["actions"], "event_labels": counts,
                                 "trace_labels": trace_counts,
                                 "passed": diagnostic["callbacks"] == 1 and diagnostic["collected"]
                                 and diagnostic["actions"] == ["WARMUP", "RECORD_AND_SAVE"]
                                 and diagnostic["p_step_attempted"] == diagnostic["p_step_completed"] == 2
                                 and all(n == 1 for n in (*counts.values(), *trace_counts.values()))}
    add("schedule_and_labels", all(x["passed"] for x in schedule_detail.values()), schedule_detail)
    add("exact_states_and_restore", all(not s["initial_differences"]
        and len(s["state_checks"]) == 5 and not any(s["state_checks"].values())
        and s["timed_final_step"] == 13 and s["diagnostic_final_step"] == 5 for s in shapes.values()),
        {label: s["state_checks"] for label, s in shapes.items()})
    add("self_interval", all(s["self_interval"]["passed"] for s in shapes.values()),
        {label: s["self_interval"] for label, s in shapes.items()})
    add("raw_timing_and_summary", all(len(s["samples_ns"]) == 10
        and s["summary"] == timing_summary(s["samples_ns"], s["targets_per_update"])
        for s in shapes.values()), "10 original positive integer ns values per shape; fixed quantile/reducers")
    output_ok = True
    for row in shapes.values():
        diagnostic = row["diagnostic"]
        output_ok &= bool(diagnostic["events"]) and bool(diagnostic["aggregates"])
        output_ok &= all(e["device_type"] == "CPU" for e in diagnostic["events"] + diagnostic["aggregates"])
        trace = json.loads((output / diagnostic["trace_file"]).read_text(encoding="utf-8"))
        output_ok &= not any(e.get("cat") in ("kernel", "gpu_memcpy", "gpu_memset") for e in trace["traceEvents"])
    add("complete_cpu_diagnostic_outputs", output_ok, "full event rows, shape-grouped aggregates and original Chrome traces")
    states = [entry for s in shapes.values() for entry in s["states"].values()]
    states += list(report["initial_state_files"].values())
    state_files_ok = all((output / e["file"]).stat().st_size == e["bytes"]
        and hashlib.sha256((output / e["file"]).read_bytes()).hexdigest() == e["sha256"] for e in states)
    add("new_output_and_saved_identities", report["new_output_directory"] and state_files_ok,
        "output created with exist_ok=False; seven own raw Tensor checkpoints retain recorded identities")
    if not all(check["passed"] for check in results):
        raise ValueError("one or more fixed checks failed; no rerun or budget extension")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "lab67-report-v1", "status": "running", "complete": False,
              "started_utc": datetime.now(timezone.utc).isoformat(), "new_output_directory": True,
              "current": {"stage": "preflight"}, "config": None, "sources": [],
              "environment": {"python": platform.python_version(),
                              "os": {"system": platform.system(), "release": platform.release(),
                                     "version": platform.version(), "machine": platform.machine()},
                              "cpu_identifier": platform.processor() or "unavailable"},
              "shapes": {}, "actual_counts": actual_counts({}),
              "initial_state_files": {}, "checks": [], "error": None}
    try:
        config = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
        report["config"], report["sources"] = config, source_identities()
        for path, expected in ((HERE / "config.json", CONFIG_SHA),
                               (DECODER_PATH, DECODER_SHA), (DESIGN_PATH, DESIGN_SHA)):
            if identity(path)["sha256"] != expected:
                raise ValueError(f"fixed identity changed: {path.name}")
        if sys.version_info[:2] != (3, 12):
            raise RuntimeError("use the fixed Python 3.12 environment")
        ascii_temp_root()
        # Imports/capability queries happen only in the CLI, never in static checks.
        import torch
        import workload
        report["environment"]["torch"] = torch.__version__
        if torch.__version__ != config["torch"]:
            raise RuntimeError("use exactly PyTorch 2.8.0+cpu")
        torch.set_default_dtype(torch.float32)
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        activities = torch.profiler.supported_activities()
        available = torch.profiler.kineto_available()
        report["environment"].update(threads=torch.get_num_threads(),
            interop_threads=torch.get_num_interop_threads(),
            initial_default_dtype=str(torch.get_default_dtype()),
            deterministic_algorithms=torch.are_deterministic_algorithms_enabled(),
            supported_activities=sorted(cpu_type(a) for a in activities), kineto_available=available)
        if not available or torch.profiler.ProfilerActivity.CPU not in activities:
            raise RuntimeError("CPU Kineto profiling is unavailable; no fallback")
        decoder = workload.load_decoder()
        write_json(output / "run-start.json", report)
        initial = None
        for label in ("T4", "T8"):
            initial = run_shape(torch, workload, decoder, config, report["sources"], label, output, report, initial)
        report["current"].update(phase="checks", stage="stored_results_only")
        final_checks(config, report, output)
        report["complete"], report["status"] = True, "complete"
        report["current"]["stage"] = "complete"
    except BaseException as error:
        report["status"] = "failed"
        report["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
        raise
    finally:
        report["actual_counts"] = actual_counts(report["shapes"])
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        report["artifacts_excluding_report"] = [
            {"file": p.relative_to(output).as_posix(), "bytes": p.stat().st_size,
             "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
            for p in sorted(output.rglob("*")) if p.is_file() and p.name != "report.json"]
        write_json(output / "report.json", report)


if __name__ == "__main__":
    main()
