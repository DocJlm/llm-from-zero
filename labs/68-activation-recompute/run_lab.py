"""Exactly one ordinary and one non-reentrant checkpoint update; CPU only."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIG_SHA = "748b33b2fc312a6023c1f227478cfb8e1ef8bc5e3abd97ae005f402946822447"
DESIGN_PATH = ROOT / "research/reading/training-systems-recompute-design.md"
DESIGN_SHA = "ddc3fecd4fa09b46027e860b35938402f71d63db6fab0a65d97e8f5c46262b1a"
DECODER_PATH = ROOT / "labs/28-transformer-block/decoder.py"
DECODER_SHA = "446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1"
OPERATIONS = ("original_forward", "loss", "backward", "optimizer")


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def source_identities():
    return [identity(p) for p in (HERE / "config.json", HERE / "mechanism.py",
                                  HERE / "run_lab.py", DECODER_PATH, DESIGN_PATH)]


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                    allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def actual_counts(arms):
    result = {operation: {field: sum(arm["counts"][operation][field] for arm in arms.values())
                          for field in ("attempted", "completed")} for operation in OPERATIONS}
    result["original_forward_completed_targets"] = sum(
        arm["valid_targets"] * arm["counts"]["original_forward"]["completed"] for arm in arms.values())
    result["region_entries"] = sum(event["event"] == "region_enter" for arm in arms.values()
                                   for event in arm["region_events"])
    result["block_entries"] = sum(event["event"] == "block_enter" for arm in arms.values()
                                  for event in arm["region_events"])
    return result


def compare_tree(torch, left, right, *, rtol=0.0, atol=0.0):
    """Read existing tensors. Never runs the model or requests more gradients."""
    result = {"passed": True, "tensor_count": 0, "exact_tensor_count": 0,
              "max_absolute_error": 0.0, "mismatches": []}
    def fail(path, reason):
        result["passed"] = False
        result["mismatches"].append({"path": path, "reason": reason})
    def visit(a, b, path):
        if isinstance(a, torch.Tensor):
            result["tensor_count"] += 1
            if (not isinstance(b, torch.Tensor) or a.dtype != b.dtype
                    or a.device != b.device or a.shape != b.shape):
                fail(path, "tensor dtype/device/shape differs")
                return
            exact = torch.equal(a, b)
            result["exact_tensor_count"] += int(exact)
            if a.is_floating_point():
                if not bool(torch.isfinite(a).all() and torch.isfinite(b).all()):
                    fail(path, "nonfinite tensor")
                else:
                    error = float((a - b).abs().max()) if a.numel() else 0.0
                    result["max_absolute_error"] = max(result["max_absolute_error"], error)
                    if not torch.allclose(a, b, rtol=rtol, atol=atol):
                        fail(path, "floating values exceed fixed tolerance")
            elif not exact:
                fail(path, "nonfloating values differ")
        elif type(a) is not type(b):
            fail(path, "container/scalar type differs")
        elif isinstance(a, dict):
            if a.keys() != b.keys():
                fail(path, "dictionary keys differ")
            else:
                for key in a:
                    visit(a[key], b[key], f"{path}.{key}")
        elif isinstance(a, (tuple, list)):
            if len(a) != len(b):
                fail(path, "container length differs")
            else:
                for index, (x, y) in enumerate(zip(a, b)):
                    visit(x, y, f"{path}[{index}]")
        elif a != b:
            fail(path, "scalar value differs")
    with torch.no_grad():
        visit(left, right, "evidence")
    return result


def save_evidence(torch, output, name, evidence, report):
    """One attempt per named file. A partial write is not silently retried."""
    if name in report["saves"]:
        return
    entry = {"file": f"{name}.pt", "attempted": True, "completed": False,
             "evidence_keys": list(evidence), "error": None}
    report["saves"][name] = entry
    try:
        path = output / entry["file"]
        with path.open("xb") as stream:
            torch.save(evidence, stream)
        data = path.read_bytes()
        entry.update(completed=True, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    except BaseException as error:
        entry["error"] = {"type": type(error).__name__, "message": str(error)}
        raise


def run_arm(torch, mechanism, decoder, config, arm, report, all_tensors):
    current = report["current"]
    current.update(arm=arm, stage="construct", math_phase="initialization")
    record = {"counts": {name: {"attempted": 0, "completed": 0} for name in OPERATIONS},
              "valid_targets": 8, "region_events": [],
              "observation": {"pack_history": [], "unpack_history": [], "at_F": {"status": "not_started"}},
              "completed_update": False}
    report["arms"][arm] = record
    evidence = {"schema": "lab68-evidence-v1", "arm": arm,
                "config": config, "sources": report["sources"]}
    all_tensors[arm] = evidence  # owner survives any later exception in this function.
    model, optimizer = mechanism.make_model(decoder, config)
    sequences = torch.tensor(config["sequences"], dtype=torch.long, device="cpu")
    ids, targets = sequences[:, :-1].clone().contiguous(), sequences[:, 1:].clone().contiguous()
    record.update(inputs=ids.tolist(), targets=targets.tolist(), input_shape=list(ids.shape),
                  valid_targets=targets.numel(), parameter_objects=len(list(model.parameters())),
                  parameter_numel=sum(p.numel() for p in model.parameters()))
    if "initial" not in all_tensors:
        all_tensors["initial"] = {"schema": "lab68-initial-v1", "config": config,
                                  "sources": report["sources"],
                                  "state": mechanism.model_state(model, optimizer)}
    initial = all_tensors["initial"]["state"]
    mechanism.restore_initial(model, optimizer, initial)
    evidence["initial_restored"] = mechanism.model_state(model, optimizer)
    record["initial_comparison"] = compare_tree(torch, initial, evidence["initial_restored"])
    if not record["initial_comparison"]["passed"]:
        raise ValueError("initial model/buffer/optimizer/RNG restoration failed")
    optimizer.zero_grad(set_to_none=True)
    current.update(stage="forward", math_phase="original_forward")
    logits, loss, observer = mechanism.forward_and_loss(
        model, ids, targets, decoder.language_loss, arm == "checkpoint", record, current)
    # F is already sampled and its temporary references are gone.
    current["stage"] = "clone_forward_evidence_after_F"
    evidence["forward"] = {"logits": logits.detach().clone(), "loss": loss.detach().clone(),
                           "cpu_rng": torch.get_rng_state().clone()}
    current.update(stage="backward", math_phase="backward")
    record["counts"]["backward"]["attempted"] += 1
    loss.backward()
    record["counts"]["backward"]["completed"] += 1
    current["stage"] = "clone_gradients"
    evidence["after_backward"] = mechanism.model_state(model, optimizer)
    current.update(stage="optimizer", math_phase="update")
    record["counts"]["optimizer"]["attempted"] += 1
    optimizer.step()
    record["counts"]["optimizer"]["completed"] += 1
    record["completed_update"] = True
    current["stage"] = "clone_updated_state"
    evidence["after_update"] = mechanism.model_state(model, optimizer)
    record["evidence_complete"] = True
    optimizer.zero_grad(set_to_none=True)
    del logits, loss, observer
    current["stage"] = "arm_complete"


def observation_check(observation):
    """Rebuild same-F grouping from recorded metadata, not historical addresses."""
    history, sample = observation["pack_history"], observation["at_F"]
    if sample.get("status") != "complete":
        return False
    live, dead = sample["reachable_slots"], sample["dead_slots"]
    ids = [row["slot"] for row in live]
    if (len(set(ids + dead)) != len(history) or sorted(ids + dead) != list(range(len(history)))
            or [row["slot"] for row in history] != list(range(len(history)))):
        return False
    metadata_keys = ("shape", "dtype", "device", "stride", "storage_offset", "numel",
                     "element_size", "logical_bytes", "storage_data_ptr", "storage_nbytes")
    if any(any(row[key] != history[row["slot"]][key] for key in metadata_keys) for row in live):
        return False
    if any(row["logical_bytes"] != row["numel"] * row["element_size"] for row in history + live):
        return False
    aliases, groups = {}, {}
    def key(row):
        return (row["device"], row["storage_data_ptr"], row["storage_nbytes"])
    for row in sample["named_objects"]:
        if row["storage_nbytes"] > 0:
            aliases.setdefault(key(row), []).append(row["name"])
    for row in live:
        if row["storage_nbytes"] > 0:
            groups.setdefault(key(row), []).append(row["slot"])
        elif row["logical_bytes"] != 0:
            return False
    reported = {(row["device"], row["storage_data_ptr"], row["storage_nbytes"]): row
                for row in sample["storage_groups"]}
    return (len(reported) == len(sample["storage_groups"]) and groups.keys() == reported.keys()
            and all(reported[k]["slots"] == slots
                    and reported[k]["also_named_by"] == sorted(aliases.get(k, [])) for k, slots in groups.items())
            and sample["empty_storage_slots"] == [r["slot"] for r in live if r["storage_nbytes"] == 0]
            and sample["historical_slot_count"] == len(history)
            and sample["historical_logical_bytes"] == sum(r["logical_bytes"] for r in history)
            and sample["reachable_slot_count"] == len(live)
            and sample["reachable_logical_bytes"] == sum(r["logical_bytes"] for r in live)
            and sample["reachable_storage_bytes"] == sum(k[2] for k in groups))


def final_checks(torch, config, report, tensors, output):
    checks = report["checks"]
    def add(name, passed, detail):
        checks.append({"name": name, "passed": bool(passed), "detail": detail})
    a, b = tensors["ordinary"], tensors["checkpoint"]
    tolerance = config["comparison"]
    identity_ok = report["sources"] == source_identities() and list(report["arms"]) == config["arms"]
    for row in report["arms"].values():
        identity_ok &= (row["initial_comparison"]["passed"] and row["input_shape"] == [2, 4]
            and row["valid_targets"] == 8 and row["inputs"] == [s[:-1] for s in config["sequences"]]
            and row["targets"] == [s[1:] for s in config["sequences"]]
            and row["parameter_objects"] == 29 and row["parameter_numel"] == 1936)
    add("identity_initial_state_and_targets", identity_ok, "fixed source/config; common model/buffers/optimizer/RNG; 8 targets per arm")
    counts = actual_counts(report["arms"])
    budget_ok = all(row["counts"][name] == {"attempted": 1, "completed": 1}
                    for row in report["arms"].values() for name in OPERATIONS)
    event_detail = {}
    for name, row in report["arms"].items():
        events = row["region_events"]
        def number(event, phase, block=None):
            return sum(e["event"] == event and e["phase"] == phase
                       and (block is None or e.get("block") == block) for e in events)
        original_ok = (number("region_enter", "original_forward") == number("region_return", "original_forward") == 1
                       and all(number("block_enter", "original_forward", i) == number("block_return", "original_forward", i) == 1 for i in (0, 1)))
        if name == "ordinary":
            recompute_ok = not any(e["phase"] == "backward" for e in events)
        else:
            recompute_ok = (number("region_enter", "backward") == 1
                and 0 <= number("region_return", "backward") <= 1
                and all(0 <= number("block_return", "backward", i) <= number("block_enter", "backward", i) <= 1 for i in (0, 1)))
        event_detail[name] = {"passed": original_ok and recompute_ok, "events": events}
    budget_ok &= (counts["original_forward_completed_targets"] == 16 and counts["region_entries"] <= 3
                  and counts["block_entries"] <= 6 and all(r["passed"] for r in event_detail.values()))
    add("finite_budget_and_recompute_entries", budget_ok, {"counts": counts, "regions": event_detail})
    forward = compare_tree(torch, {k: a["forward"][k] for k in ("logits", "loss")},
                           {k: b["forward"][k] for k in ("logits", "loss")}, **tolerance)
    add("forward_and_loss", forward["passed"], forward)
    gradients = compare_tree(torch, a["after_backward"]["gradients"], b["after_backward"]["gradients"], **tolerance)
    all_present = all(len(arm["after_backward"]["gradients"]) == 29
        and all(isinstance(g, torch.Tensor) and g.dtype == torch.float64 and g.device.type == "cpu"
                for g in arm["after_backward"]["gradients"].values()) for arm in (a, b))
    add("all_parameter_gradients", gradients["passed"] and all_present, gradients)
    updated = compare_tree(torch, {k: a["after_update"][k] for k in ("model", "optimizer", "buffers")},
                           {k: b["after_update"][k] for k in ("model", "optimizer", "buffers")}, **tolerance)
    changed = all(any(not torch.equal(arm["initial_restored"]["model"][name], tensor)
                      for name, tensor in arm["after_update"]["model"].items()) for arm in (a, b))
    steps = all(len(arm["after_update"]["optimizer"]["state"]) == 29
                and all(float(state["step"]) == 1.0 for state in arm["after_update"]["optimizer"]["state"].values()) for arm in (a, b))
    add("one_update_parameters_and_optimizer", updated["passed"] and changed and steps,
        {"comparison": updated, "both_changed_parameters": changed, "all_adam_steps_one": steps})
    rng_buffer_ok = True
    for arm in (a, b):
        initial = arm["initial_restored"]
        rng_buffer_ok &= torch.equal(initial["cpu_rng"], arm["forward"]["cpu_rng"])
        for phase in ("after_backward", "after_update"):
            rng_buffer_ok &= torch.equal(initial["cpu_rng"], arm[phase]["cpu_rng"])
            rng_buffer_ok &= compare_tree(torch, initial["buffers"], arm[phase]["buffers"])["passed"]
    add("cpu_rng_and_buffers", rng_buffer_ok, "no random forward op in this fixture; this does not validate Dropout or device RNG replay")
    observations = {name: observation_check(row["observation"]) for name, row in report["arms"].items()}
    report["observation_comparison"] = {name: {field: row["observation"]["at_F"][field]
        for field in ("historical_slot_count", "historical_logical_bytes", "reachable_slot_count", "reachable_logical_bytes", "reachable_storage_bytes")}
        for name, row in report["arms"].items()}
    add("outer_slots_same_point_aliases", all(observations.values()), observations)
    saved = {}
    for name, expected in report["saves"].items():
        path = output / expected["file"]
        raw = path.read_bytes()
        if not expected["completed"] or len(raw) != expected["bytes"] or hashlib.sha256(raw).hexdigest() != expected["sha256"]:
            raise ValueError("own evidence file identity changed")
        decoded = torch.load(path, map_location="cpu", weights_only=True)
        saved[name] = compare_tree(torch, tensors[name], decoded)
    add("new_output_and_readable_evidence", report["new_output_directory"]
        and set(saved) == {"initial", "ordinary", "checkpoint"} and all(v["passed"] for v in saved.values()), saved)
    if not all(check["passed"] for check in checks):
        raise ValueError("fixed check failed; inputs/tolerances/budget are not adjusted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "lab68-report-v1", "status": "running", "complete": False,
              "new_output_directory": True, "started_utc": datetime.now(timezone.utc).isoformat(),
              "current": {"stage": "preflight"}, "config": None, "sources": [], "arms": {},
              "actual_counts": actual_counts({}), "saves": {}, "checks": [], "error": None,
              "environment": {"python": platform.python_version(), "os": platform.system(),
                              "os_release": platform.release(), "machine": platform.machine(),
                              "cpu_identifier": platform.processor() or "unavailable"}}
    tensors, torch_module = {}, None
    try:
        config = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
        report["config"], report["sources"] = config, source_identities()
        for path, expected in ((HERE / "config.json", CONFIG_SHA), (DECODER_PATH, DECODER_SHA), (DESIGN_PATH, DESIGN_SHA)):
            if identity(path)["sha256"] != expected:
                raise ValueError(f"fixed identity changed: {path.name}")
        if sys.version_info[:2] != (3, 12):
            raise RuntimeError("use Python 3.12")
        import torch
        import mechanism
        torch_module = torch
        if str(torch.__version__) != config["torch"]:
            raise RuntimeError("use exactly PyTorch 2.8.0+cpu")
        torch.set_default_dtype(torch.float32)
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        torch.manual_seed(config["seed"])
        report["environment"].update(torch=str(torch.__version__), threads=torch.get_num_threads(),
            interop_threads=torch.get_num_interop_threads(), initial_default_dtype=str(torch.get_default_dtype()),
            deterministic_algorithms=torch.are_deterministic_algorithms_enabled())
        decoder = mechanism.load_decoder()
        write_json(output / "run-start.json", report)
        for arm in config["arms"]:
            run_arm(torch, mechanism, decoder, config, arm, report, tensors)
            report["actual_counts"] = actual_counts(report["arms"])
            report["current"]["stage"] = "save_completed_arm_evidence"
            for name in ("initial", arm):
                save_evidence(torch, output, name, tensors[name], report)
            write_json(output / "report.json", report)
        report["current"].update(stage="read_existing_evidence_checks", math_phase="no_model_calls")
        final_checks(torch, config, report, tensors, output)
        report["status"], report["complete"] = "complete", True
        report["current"]["stage"] = "complete"
    except BaseException as error:
        report["status"] = "failed"
        report["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        arm = report["arms"].get(report["current"].get("arm"))
        if arm and arm["counts"]["optimizer"]["attempted"] > arm["counts"]["optimizer"]["completed"]:
            report["error"]["optimizer_partial_state"] = (
                "Unknown: optimizer.step did not return completely; it may have changed some "
                "parameters/state before raising. This is not rollback and is not safe to retry automatically.")
        raise
    finally:
        report["actual_counts"] = actual_counts(report["arms"])
        # Save already completed arrays on ordinary failure; no update or failed
        # file is retried. The original exception remains the primary error.
        if torch_module is not None:
            for name, evidence in tensors.items():
                if name not in report["saves"]:
                    try:
                        save_evidence(torch_module, output, name, evidence, report)
                    except BaseException:
                        report["status"], report["complete"] = "failed", False
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        report["artifacts_excluding_report"] = [
            {"file": path.relative_to(output).as_posix(), "bytes": path.stat().st_size,
             "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            for path in sorted(output.iterdir()) if path.is_file() and path.name != "report.json"]
        write_json(output / "report.json", report)


if __name__ == "__main__":
    main()
