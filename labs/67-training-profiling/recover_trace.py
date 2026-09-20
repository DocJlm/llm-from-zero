"""Repair only native trace delivery: two S3->S5 branches, no timing rerun.

Only the known, self-produced first-run bundle is accepted. Its state provenance
stays historical; this script's provenance is recorded separately. No retry loop.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import traceback

import run_lab as driver
from trace_export import ascii_temp_root

HERE = Path(__file__).resolve().parent
OLD = HERE / "results/reference-v1"
OUTPUT = HERE / "results/trace-recovery-v1"
OLD_REPORT_SHA = "0412ad72cdb7b7fe0029f53752f6bac2c2b91c2c6ffce7e42af2220da3d5859a"
OLD_DRIVER_SHA = "42e5c530ea6a0adb63f0c986489af2cecfab39826e7298aa8bd9fc824b450862"


def verified_bytes(path, sha, size=None):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha or (size is not None and len(raw) != size):
        raise ValueError(f"historical identity changed: {path.name}")
    return raw


def load_historical(torch, relative, historical):
    entry = next(e for e in historical["artifacts_excluding_report"] if e["file"] == relative)
    path = OLD / relative
    verified_bytes(path, entry["sha256"], entry["bytes"])
    return torch.load(path, map_location="cpu", weights_only=True)


def counts_so_far(shapes):
    out = {op: {field: sum(s["counts"][phase][op][field]
                            for s in shapes.values() for phase in ("profiler_warmup", "profiler_active"))
                for field in ("attempted", "completed")}
           for op in ("update", "forward", "loss", "backward", "optimizer")}
    out["target_presentations"] = sum(s["targets_per_update"] * s["counts"][phase]["forward"]["completed"]
                                     for s in shapes.values() for phase in ("profiler_warmup", "profiler_active"))
    return out


def main():
    OUTPUT.mkdir(parents=True, exist_ok=False)
    report = {"schema": "lab67-trace-recovery-v1", "status": "running",
              "started_utc": datetime.now(timezone.utc).isoformat(),
              "historical_report_sha256": OLD_REPORT_SHA,
              "historical_source_commit": "efe3e72f19172b12b41e28191092960877a3f524",
              "historical_status": "failed; preserved unchanged",
              "ordinary_timing_updates": 0, "budget": {"updates": 4, "targets": 48},
              "current": {"stage": "preflight"}, "shapes": {}, "checks": [], "error": None}
    try:
        historical = json.loads(verified_bytes(OLD / "report.json", OLD_REPORT_SHA))
        config, lineage = historical["config"], historical["sources"]
        # The old driver was committed before the run. Other computational
        # sources must still exactly match; the new export wrapper is separate.
        for entry in lineage:
            if entry["path"] == "labs/67-training-profiling/run_lab.py":
                if entry["sha256"] != OLD_DRIVER_SHA:
                    raise ValueError("unexpected historical driver")
            else:
                verified_bytes(driver.ROOT / entry["path"], entry["sha256"], entry["bytes"])
        report["historical_sources"] = lineage
        report["recovery_sources"] = driver.source_identities() + [driver.identity(Path(__file__))]
        report["config"] = config
        ascii_temp_root()
        import torch
        import workload
        if platform.python_version_tuple()[:2] != ("3", "12") or torch.__version__ != config["torch"]:
            raise RuntimeError("recovery requires the original Python 3.12 / Torch 2.8.0+cpu")
        torch.set_default_dtype(torch.float32)
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        if not torch.profiler.kineto_available() or torch.profiler.ProfilerActivity.CPU not in torch.profiler.supported_activities():
            raise RuntimeError("native CPU profiling unavailable")
        report["environment"] = {"python": platform.python_version(), "torch": torch.__version__,
                                 "os": platform.platform(), "cpu_identifier": platform.processor(),
                                 "threads": torch.get_num_threads(), "interop_threads": torch.get_num_interop_threads()}
        decoder = workload.load_decoder()
        options = config["profiler"]
        for label in ("T4", "T8"):
            (OUTPUT / label).mkdir()
            ids, targets = workload.make_batch(config["sequences"][label])
            row = {"counts": {phase: workload.new_counts() for phase in ("profiler_warmup", "profiler_active")},
                   "targets_per_update": targets.numel(), "state_checks": {}, "states": {},
                   "diagnostic": {"callbacks": 0, "events": [], "aggregates": [], "actions": [],
                                  "p_step_attempted": 0, "p_step_completed": 0, "collected": False},
                   "diagnostic_final_step": 3}
            report["shapes"][label] = row
            current = report["current"]
            current.update(shape=label, stage="load_historical_S3")
            s3 = load_historical(torch, f"{label}/S3.pt", historical)
            model, optimizer = workload.restore(decoder, s3, config, lineage, ids, targets)
            restored = workload.snapshot(model, optimizer, ids, targets, 3, config, lineage)
            row["state_checks"]["restored_S3"] = workload.differences(s3, restored)
            if row["state_checks"]["restored_S3"]:
                raise ValueError("historical S3 mismatch")
            del restored, s3
            diagnostic = row["diagnostic"]
            def on_trace_ready(profiler):
                driver.collect_diagnostic(profiler, OUTPUT, label, diagnostic, current)
            schedule = torch.profiler.schedule(**{k: options[k] for k in ("wait", "warmup", "active", "repeat")})
            with torch.profiler.profile(
                activities=[torch.profiler.ProfilerActivity.CPU], schedule=schedule,
                record_shapes=options["record_shapes"], profile_memory=options["profile_memory"],
                with_flops=options["with_flops"], with_stack=options["with_stack"],
                with_modules=options["with_modules"], acc_events=options["acc_events"],
                on_trace_ready=on_trace_ready,
            ) as profiler:
                for index, phase in enumerate(("profiler_warmup", "profiler_active")):
                    current.update(phase=phase, model_step_before=3 + index)
                    diagnostic["actions"].append(profiler.current_action.name)
                    workload.update(model, optimizer, ids, targets, decoder.language_loss,
                                    row["counts"][phase], current, annotations=True)
                    row["diagnostic_final_step"] = 4 + index
                    current["stage"] = "profiler_step"
                    diagnostic["p_step_attempted"] += 1
                    profiler.step()
                    diagnostic["p_step_completed"] += 1
            current["stage"] = "compare_and_save_new_S5"
            s5 = workload.snapshot(model, optimizer, ids, targets, 5, config, lineage)
            expected = load_historical(torch, f"{label}/timed-S5.pt", historical)
            row["state_checks"]["S5_equal_original_timed_S5"] = workload.differences(s5, expected)
            driver.save_state(torch, OUTPUT, f"{label}/recovered-S5.pt",
                              {"state": s5, "recovery_sources": report["recovery_sources"]}, row["states"])
            if row["state_checks"]["S5_equal_original_timed_S5"]:
                raise ValueError("recovery S5 differs; no extra update")
            row["self_interval"] = driver.self_interval_check(diagnostic["events"])
            trace = json.loads((OUTPUT / diagnostic["trace_file"]).read_bytes())
            row["trace_label_counts"] = {name: sum(e.get("name") == name and e.get("ph") == "X"
                                                   for e in trace["traceEvents"]) for name in driver.LABELS}
            row["event_label_counts"] = {name: sum(e["key"] == name and e["is_user_annotation"]
                                                  for e in diagnostic["events"]) for name in driver.LABELS}
            row["schedule_and_labels_passed"] = (
                diagnostic["actions"] == ["WARMUP", "RECORD_AND_SAVE"]
                and diagnostic["callbacks"] == 1 and diagnostic["collected"]
                and diagnostic["p_step_attempted"] == diagnostic["p_step_completed"] == 2
                and all(n == 1 for n in (*row["trace_label_counts"].values(), *row["event_label_counts"].values())))
            if not row["schedule_and_labels_passed"] or not row["self_interval"]["passed"]:
                raise ValueError("recovered trace check failed")
            del model, optimizer, s5, expected
            driver.write_json(OUTPUT / "report.json", report)
        completed = counts_so_far(report["shapes"])
        if any(completed[op] != {"attempted": 4, "completed": 4}
               for op in ("update", "forward", "loss", "backward", "optimizer")) or completed["target_presentations"] != 48:
            raise ValueError("recovery budget mismatch")
        verified_bytes(OLD / "report.json", OLD_REPORT_SHA)
        if report["recovery_sources"] != driver.source_identities() + [driver.identity(Path(__file__))]:
            raise ValueError("recovery sources changed")
        report["checks"] = ["fixed_historical_bundle", "four_updates_48_targets", "exact_S3_S5",
                            "native_trace_cycle_and_labels", "raw_self_interval", "original_report_unchanged"]
        report["status"] = "complete"
        report["current"]["stage"] = "complete"
    except BaseException as error:
        report["status"] = "failed"
        report["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
        raise
    finally:
        actual = counts_so_far(report["shapes"])
        report["actual_counts"] = actual
        report["cumulative_counts"] = {"updates": 30 + actual["update"]["completed"],
                                       "targets": 360 + actual["target_presentations"],
                                       "ordinary_timing_updates": 20,
                                       "separate_zero_model_export_probes": 1}
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        report["artifacts_excluding_report"] = [
            {"file": p.relative_to(OUTPUT).as_posix(), "bytes": p.stat().st_size,
             "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
            for p in sorted(OUTPUT.rglob("*")) if p.is_file() and p.name != "report.json"]
        driver.write_json(OUTPUT / "report.json", report)


if __name__ == "__main__":
    main()
