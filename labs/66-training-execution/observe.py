"""Observe two fixed CPU updates, with an uninstrumented numerical control.

Object metadata and packed weak references are not a whole-process memory profiler.
"""
from __future__ import annotations

if not __debug__:
    raise RuntimeError("Run without -O/-OO; this lab keeps explicit validation enabled.")

import argparse
from contextlib import nullcontext
from dataclasses import asdict
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import sys
import traceback
import weakref

import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DECODER = ROOT / "labs/28-transformer-block/decoder.py"
DECODER_SHA = "446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def save_json(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def load_decoder():
    require(identity(DECODER)["sha256"] == DECODER_SHA, "Lab28 source changed")
    name = "lab66_fixed_decoder"
    spec = importlib.util.spec_from_file_location(name, DECODER)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    before = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


def tensor_info(tensor):
    storage = tensor.untyped_storage()
    return {"shape": list(tensor.shape), "stride": list(tensor.stride()),
            "dtype": str(tensor.dtype), "device": str(tensor.device),
            "numel": tensor.numel(), "logical_bytes": tensor.numel() * tensor.element_size(),
            "storage_bytes": storage.nbytes(), "storage_offset": tensor.storage_offset(),
            "storage_address_in_this_process": hex(storage.data_ptr()),
            "requires_grad": tensor.requires_grad}


def storage_key(info):
    return (info["device"], info["storage_address_in_this_process"], info["storage_bytes"])


def storage_summary(rows):
    groups = {}
    for row in rows:
        info = row["tensor"]
        key = storage_key(info)
        groups.setdefault(key, {"device": key[0], "address_in_this_process": key[1],
                                "bytes": key[2], "owners": []})["owners"].append(row["name"])
    return {"logical_bytes_sum": sum(row["tensor"]["logical_bytes"] for row in rows),
            "unique_storage_bytes_at_this_checkpoint": sum(key[2] for key in groups),
            "storage_groups": list(groups.values())}


def values(tensor):
    return {"dtype": str(tensor.dtype), "shape": list(tensor.shape),
            "values": tensor.detach().tolist()}


def numerical_state(model, optimizer, include_gradients=False):
    result = {"parameters": {}, "optimizer": {}}
    if include_gradients:
        result["gradients"] = {}
    for name, parameter in model.named_parameters():
        result["parameters"][name] = values(parameter)
        if include_gradients:
            result["gradients"][name] = None if parameter.grad is None else values(parameter.grad)
        # Reading defaultdict[p] would insert a state; observation must not do so.
        state = optimizer.state.get(parameter)
        if state:
            result["optimizer"][name] = {key: values(value) if isinstance(value, torch.Tensor) else value
                                          for key, value in state.items()}
    return result


class Observer:
    def __init__(self):
        self.module_events = []
        self.saved_events = []
        self.packed_refs = []
        self.unpack_events = []
        self.update = 0

    def module_hook(self, name):
        def hook(module, args, output):
            self.module_events.append({"update": self.update, "module": name,
                                       "inputs": [tensor_info(x) for x in args if isinstance(x, torch.Tensor)],
                                       "output": tensor_info(output) if isinstance(output, torch.Tensor) else None})
        return hook

    def pack(self, tensor):
        packed = tensor.detach()
        self.saved_events.append({"slot": len(self.packed_refs), "update": self.update,
                                  "tensor_at_pack": tensor_info(tensor)})
        self.packed_refs.append(weakref.ref(packed))
        return packed

    def unpack(self, packed):
        # No external strong reference is kept after this callback.
        self.unpack_events.append({"update": self.update, "tensor": tensor_info(packed)})
        return packed

    def reachable_at_checkpoint(self):
        rows = []
        dead_slots = []
        for slot, reference in enumerate(self.packed_refs):
            tensor = reference()
            if tensor is None:
                dead_slots.append(slot)
            else:
                rows.append({"name": f"packed_slot:{slot}", "tensor": tensor_info(tensor)})
            # In particular, don't leave the last loop Tensor alive until the next phase.
            del tensor
        return rows, dead_slots


def checkpoint(name, update, model, optimizer, inputs, targets, observer, logits=None, loss=None):
    rows = []

    def add(owner, category, tensor):
        rows.append({"name": owner, "category": category, "tensor": tensor_info(tensor)})

    for owner, parameter in model.named_parameters():
        add(f"parameter:{owner}", "parameters", parameter)
        if parameter.grad is not None:
            add(f"gradient:{owner}", "gradients", parameter.grad)
        for field, value in optimizer.state.get(parameter, {}).items():
            if isinstance(value, torch.Tensor):
                add(f"optimizer:{owner}:{field}", "optimizer_step" if field == "step" else "optimizer_moments", value)
    for owner, buffer in model.named_buffers():
        add(f"buffer:{owner}", "buffers", buffer)
    add("inputs", "inputs", inputs)
    add("targets", "targets", targets)
    if logits is not None:
        add("logits", "retained_outputs", logits)
    if loss is not None:
        add("loss", "retained_outputs", loss)
    packed, dead_slots = observer.reachable_at_checkpoint() if observer else ([], [])
    categories = {}
    for row in rows:
        categories[row["category"]] = categories.get(row["category"], 0) + row["tensor"]["logical_bytes"]
    return {"phase": name, "update": update, "optimizer_state_entries": len(optimizer.state),
            "category_logical_bytes": categories, "known_owned_tensors": rows,
            "known_owned_storages": storage_summary(rows),
            "packed_wrappers_reachable": packed, "packed_wrappers_dead": dead_slots,
            "packed_reachable_storages": storage_summary(packed),
            "known_plus_packed_storages": storage_summary(rows + packed)}


def run_arm(name, config, decoder, output, execution):
    torch.set_default_dtype(torch.float32)
    decoder.configure_cpu(config["seed"])
    model = decoder.TinyDecoder(decoder.Config(**config["model"]))
    require(asdict(model.config) == config["model"], "model config mismatch")
    sequences = torch.tensor(config["sequences"], dtype=torch.long)
    inputs, targets = sequences[:, :-1].clone(), sequences[:, 1:].clone()
    del sequences
    optimizer_options = dict(config["optimizer"])
    optimizer_options["betas"] = tuple(optimizer_options["betas"])
    optimizer = torch.optim.AdamW(model.parameters(), **optimizer_options)
    optimizer.zero_grad(set_to_none=True)
    observer = Observer() if name == "observed" else None
    handles = []
    if observer:
        handles = [module.register_forward_hook(observer.module_hook(label or "<model>"))
                   for label, module in model.named_modules()]
    report = {"arm": name, "initial_values": numerical_state(model, optimizer),
              "phase_snapshots": [], "updates": [], "complete": False,
              "parameters": sum(p.numel() for p in model.parameters()),
              "parameter_objects": sum(1 for _ in model.parameters())}
    report["phase_snapshots"].append(checkpoint("initialized", 0, model, optimizer, inputs, targets, observer))
    try:
        for update in range(1, config["updates_per_arm"] + 1):
            optimizer.zero_grad(set_to_none=True)
            if observer:
                observer.update = update
            context = torch.autograd.graph.saved_tensors_hooks(observer.pack, observer.unpack) if observer else nullcontext()
            execution[name]["forward_attempted"] += 1
            with context:
                logits = model(inputs)
                loss = decoder.language_loss(logits, targets)
            execution[name]["forward_completed"] += 1
            execution[name]["target_presentations"] += targets.numel()
            require(bool(torch.isfinite(loss)), "nonfinite loss")
            row = {"update": update, "loss": loss.detach().item(), "logits": values(logits), "complete": False}
            report["updates"].append(row)
            report["phase_snapshots"].append(checkpoint("forward_and_loss", update, model, optimizer, inputs, targets, observer, logits, loss))
            execution[name]["backward_attempted"] += 1
            loss.backward()
            execution[name]["backward_completed"] += 1
            require(all(p.grad is not None and bool(torch.isfinite(p.grad).all()) for p in model.parameters()), "missing or nonfinite gradient")
            report["phase_snapshots"].append(checkpoint("backward", update, model, optimizer, inputs, targets, observer, logits, loss))
            row["before_step"] = numerical_state(model, optimizer, include_gradients=True)
            execution[name]["optimizer_step_attempted"] += 1
            optimizer.step()
            execution[name]["optimizer_step_completed"] += 1
            require(all(bool(torch.isfinite(p).all()) for p in model.parameters()), "nonfinite parameter after step")
            report["phase_snapshots"].append(checkpoint("optimizer_step", update, model, optimizer, inputs, targets, observer, logits, loss))
            row["after_step"] = numerical_state(model, optimizer, include_gradients=True)
            optimizer.zero_grad(set_to_none=True)
            report["phase_snapshots"].append(checkpoint("zero_grad", update, model, optimizer, inputs, targets, observer, logits, loss))
            del logits, loss
            report["phase_snapshots"].append(checkpoint("drop_outputs", update, model, optimizer, inputs, targets, observer))
            row["complete"] = True
        report["complete"] = True
        return report
    finally:
        for handle in handles:
            handle.remove()
        if observer:
            report["module_events"] = observer.module_events
            report["saved_events"] = observer.saved_events
            report["unpack_events"] = observer.unpack_events
        save_json(output / f"{name}.json", report)


def inspect_results(control, observed, config):
    checks = []

    def check(name, condition):
        checks.append({"name": name, "passed": bool(condition)})

    expected = config["expected"]
    check("same_initial_values", control["initial_values"] == observed["initial_values"])
    check("two_updates_per_arm", len(control["updates"]) == len(observed["updates"]) == 2)
    check("hook_preserves_two_step_numerical_trajectory", control["updates"] == observed["updates"])
    for report in (control, observed):
        prefix = report["arm"]
        check(prefix + ":parameter_accounting", report["parameters"] == expected["parameters"] and report["parameter_objects"] == expected["parameter_objects"])
        initial = report["phase_snapshots"][0]
        check(prefix + ":initial_owned_storage", initial["optimizer_state_entries"] == 0 and initial["category_logical_bytes"] == {
            "parameters": 15488, "buffers": 128, "inputs": 64, "targets": 64})
        for update in (1, 2):
            phases = {s["phase"]: s for s in report["phase_snapshots"] if s["update"] == update}
            check(f"{prefix}:{update}:state_laziness", phases["forward_and_loss"]["optimizer_state_entries"] == (0 if update == 1 else 29))
            check(f"{prefix}:{update}:all_gradients_present", phases["backward"]["category_logical_bytes"].get("gradients") == expected["gradient_bytes"])
            after = phases["optimizer_step"]["category_logical_bytes"]
            check(f"{prefix}:{update}:optimizer_payload", after.get("optimizer_moments") == expected["moment_bytes"] and after.get("optimizer_step") == expected["step_bytes"])
            cleared = phases["zero_grad"]["category_logical_bytes"]
            check(f"{prefix}:{update}:zero_grad_keeps_state_and_outputs", "gradients" not in cleared and cleared.get("optimizer_moments") == expected["moment_bytes"] and cleared.get("retained_outputs") == 456)
            check(f"{prefix}:{update}:drop_named_outputs", "retained_outputs" not in phases["drop_outputs"]["category_logical_bytes"])
            row = report["updates"][update - 1]
            check(f"{prefix}:{update}:actual_parameter_change", row["before_step"]["parameters"] != row["after_step"]["parameters"])
            check(f"{prefix}:{update}:optimizer_counters", all(state["step"]["values"] == update for state in row["after_step"]["optimizer"].values()))
    for update in (1, 2):
        events = {e["module"]: e for e in observed["module_events"] if e["update"] == update}
        shapes = {"token_embedding": [2, 4, 8], "position_embedding": [4, 8],
                  "blocks.0.attention.qkv": [2, 4, 24], "blocks.1.ffn.up": [2, 4, 32], "<model>": [2, 4, 7]}
        check(f"observed:{update}:module_boundary_shapes", all(events.get(k, {}).get("output", {}).get("shape") == v for k, v in shapes.items()))
        phase = next(s for s in observed["phase_snapshots"] if s["update"] == update and s["phase"] == "forward_and_loss")
        check(f"observed:{update}:saved_wrapper_observations", bool(phase["packed_wrappers_reachable"]) and any(len(g["owners"]) > 1 for g in phase["known_plus_packed_storages"]["storage_groups"]))
    return {"checks": checks, "all_passed": all(x["passed"] for x in checks),
            "scope": "Fixed CPU shape/state accounting and two-step numerical control only; not a memory or performance equivalence proof."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(platform.python_version_tuple()[:2] == ("3", "12"), "Use the documented Python3.12 environment")
    require(str(torch.__version__) == "2.8.0+cpu", "Use the fixed PyTorch2.8.0+cpu environment")
    require(not args.output.exists(), "Output already exists; choose a new path")
    config = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
    decoder = load_decoder()
    args.output.mkdir(parents=True, exist_ok=False)
    costs = {arm: {f"{kind}_{state}": 0 for kind in ("forward", "backward", "optimizer_step") for state in ("attempted", "completed")} for arm in config["arms"]}
    for cost in costs.values():
        cost["target_presentations"] = 0
    manifest = {"schema": "lab66-observation-v1", "config": config,
                "sources": [identity(HERE / "observe.py"), identity(HERE / "config.json"), identity(DECODER)],
                "environment": {"python": platform.python_version(), "torch": str(torch.__version__),
                                "device": "cpu", "default_dtype": "float32", "compute_dtype": "float64", "threads": 1},
                "execution": costs, "complete": False,
                "address_scope": "Addresses only identify simultaneous storage in this process, never cross-time lifetime or cross-run identity.",
                "packed_scope": "Weak references expose only this observer's packed wrappers; a dead wrapper does not prove its shared storage was freed.",
                "not_measured": config["not_measured"]}
    save_json(args.output / "run-start.json", manifest)
    try:
        control = run_arm("control", config, decoder, args.output, costs)
        observed = run_arm("observed", config, decoder, args.output, costs)
        result = inspect_results(control, observed, config)
        save_json(args.output / "checks.json", result)
        require(result["all_passed"], "Fixed checks failed; preserve results and inspect checks.json")
        manifest["complete"] = True
        print(json.dumps({"complete": True, "checks": len(result["checks"]), "execution": costs}, ensure_ascii=False))
    except BaseException as error:
        manifest["failure"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        raise
    finally:
        save_json(args.output / "execution.json", manifest)


if __name__ == "__main__":
    main()
