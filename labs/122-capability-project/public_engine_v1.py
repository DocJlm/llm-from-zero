"""Shared training loop and immutable complete-update checkpoints for one or many ranks."""
from pathlib import Path
import copy
import hashlib
import json
import math
import os
import time
import torch
from task_v1 import require
from public_steps_v1 import GlobalOrder, backward_global_update
from public_io_v1 import write_json, append_json, identity, digest_file, verify_file


def clone_cpu(value):
    if isinstance(value, torch.Tensor):
        return value.detach().cpu().clone()
    if isinstance(value, dict):
        return {k: clone_cpu(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clone_cpu(v) for v in value]
    if isinstance(value, tuple):
        return tuple(clone_cpu(v) for v in value)
    return copy.deepcopy(value)


def order_digest(state):
    payload = json.dumps({k: v for k, v in state.items() if k != "rng"}, sort_keys=True).encode()+bytes(state["rng"].tolist())
    return hashlib.sha256(payload).hexdigest()


class Runtime:
    def __init__(self, rank=0, world=1, device="cpu"):
        self.rank, self.world, self.device = rank, world, torch.device(device)

    def barrier(self):
        if self.world > 1:
            torch.distributed.barrier()

    def synchronize(self):
        if self.device.type == "cuda":
            torch.cuda.synchronize(self.device)

    def gather(self, value):
        if self.world == 1:
            return [value]
        output = [None]*self.world
        torch.distributed.all_gather_object(output, value)
        return output

    def reduce_sum(self, value):
        number = torch.tensor(value, dtype=torch.float64, device=self.device)
        if self.world > 1:
            torch.distributed.all_reduce(number, op=torch.distributed.ReduceOp.SUM)
        return float(number)

    def rng(self, order):
        state = order.state()
        return {"rank": self.rank, "torch_cpu": torch.get_rng_state().clone(),
                "cuda": torch.cuda.get_rng_state(self.device).cpu() if self.device.type == "cuda" else None,
                "order_digest": order_digest(state)}

    def resource(self):
        result = {"rank": self.rank, "device": str(self.device)}
        if self.device.type == "cuda":
            result.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(self.device),
                          peak_reserved_bytes=torch.cuda.max_memory_reserved(self.device),
                          device_name=torch.cuda.get_device_name(self.device))
        else:
            result.update(peak_allocated_bytes=None, peak_reserved_bytes=None)
        return result


def weight_payload(model, method, step):
    require(model.lm_head.weight is model.model.embed_tokens.weight, "shared language head required")
    if method == "full" and step == 0:
        return {"kind": "base_reference", "tensors": {}}
    state = model.state_dict()
    if method == "full":
        names = set(state)-{"lm_head.weight"}
        kind = "full_without_tied_duplicate"
    else:
        names = {n for n, p in model.named_parameters() if p.requires_grad}
        require(names and all(n.endswith((".lora_A", ".lora_B")) for n in names), "adapter-only trainables")
        kind = "direct_lora"
    return {"kind": kind, "tensors": {n: clone_cpu(state[n]) for n in sorted(names)}}


def load_weights(model, payload, method, step):
    state = model.state_dict()
    if method == "full" and step == 0:
        require(payload == {"kind": "base_reference", "tensors": {}}, "base-reference checkpoint")
        return
    expected = (set(state)-{"lm_head.weight"} if method == "full"
                else {n for n, p in model.named_parameters() if p.requires_grad})
    require(payload["kind"] == ("full_without_tied_duplicate" if method == "full" else "direct_lora"), "weight format")
    values = payload["tensors"]
    require(set(values) == expected, "exact checkpoint tensor names")
    for name, value in values.items():
        require(type(value) is torch.Tensor and value.shape == state[name].shape
                and value.dtype == torch.float32 and bool(torch.isfinite(value).all()), "checkpoint tensor shape/dtype/finite")
    result = model.load_state_dict(values, strict=False)
    require(not result.unexpected_keys and set(result.missing_keys) == set(state)-expected, "checkpoint load keys")
    require(model.lm_head.weight is model.model.embed_tokens.weight, "shared head after load")


def validate_state(state, expected_identity):
    require(type(state) is dict and state.get("schema") == "lab122-public-full-state-v1", "complete public state required")
    require(state.get("identity") == expected_identity, "run identity changed")
    step = state.get("step")
    require(type(step) is int and 0 <= step <= expected_identity["planned_steps"], "completed step")
    require(len(state["history"]) == step and [x["step"] for x in state["history"]] == list(range(1, step+1)), "complete ordered history")
    require(state["sample_presentations"] == 16*step and
            state["target_presentations"] == sum(r["global_target_tokens"] for r in state["history"]), "presentation counters")
    require(all(math.isfinite(r[k]) for r in state["history"] for k in ["mean_nll", "grad_norm"]), "finite history")
    order = GlobalOrder(expected_identity["train_rows"], expected_identity["seed"])
    order.restore(state["order"])
    require(order.epochs == ((16*step-1)//order.size+1 if step else 0)
            and order.cursor == ((16*step-1)%order.size+1 if step else 0), "order cursor versus consumed examples")
    require([v["step"] for v in state["validation"]] ==
            [n for n in expected_identity["observe_steps"] if n <= step], "validation timeline")
    rng = state["rank_rng"]
    require(len(rng) == expected_identity["cohort"]["world_size"] and
            [r["rank"] for r in rng] == list(range(len(rng))), "all rank RNG states")
    require({r["order_digest"] for r in rng} == {order_digest(state["order"])}, "rank order disagreement")
    require(all(type(r["torch_cpu"]) is torch.Tensor and r["torch_cpu"].dtype == torch.uint8 for r in rng), "CPU RNG state")
    names = state["trainable_names"]
    optimizer = state["optimizer"]
    require(len(optimizer["param_groups"]) == 1 and
            optimizer["param_groups"][0]["params"] == list(range(len(names))), "optimizer parameter order")
    require(len(optimizer["state"]) == (len(names) if step else 0), "optimizer moment count")
    group = optimizer["param_groups"][0]
    settings = expected_identity["optimizer"]
    require(group["lr"] == expected_identity["learning_rate"]
            and tuple(group["betas"]) == tuple(settings["betas"])
            and group["eps"] == settings["eps"] and group["weight_decay"] == settings["weight_decay"]
            and group["foreach"] is False and group["fused"] is False
            and not group["amsgrad"] and not group["maximize"], "optimizer settings changed")
    spec = state["trainable_spec"]
    require([s["name"] for s in spec] == names, "trainable shape inventory")
    for index, slot in optimizer["state"].items():
        require(set(slot) == {"step", "exp_avg", "exp_avg_sq"} and float(slot["step"]) == step, "optimizer moment fields/step")
        require(all(bool(torch.isfinite(v).all()) for v in slot.values()), "finite optimizer moments")
        require(all(list(slot[k].shape) == spec[index]["shape"] and slot[k].dtype == torch.float32
                    for k in ["exp_avg", "exp_avg_sq"]), "optimizer moment shape/dtype")
    return state


def restore_state(state, expected_identity, model, optimizer, order, runtime):
    validate_state(state, expected_identity)
    names = [name for name, p in model.named_parameters() if p.requires_grad]
    require(names == state["trainable_names"], "trainable order changed")
    load_weights(model, state["weights"], expected_identity["method"], state["step"])
    optimizer.load_state_dict(clone_cpu(state["optimizer"]))
    order.restore(state["order"])
    rng = state["rank_rng"][runtime.rank]
    torch.set_rng_state(rng["torch_cpu"].clone())
    if runtime.device.type == "cuda":
        require(type(rng["cuda"]) is torch.Tensor, "CUDA RNG missing")
        torch.cuda.set_rng_state(rng["cuda"], runtime.device)
    else:
        require(rng["cuda"] is None, "CPU fixture cannot resume CUDA RNG")


def checkpoint(path, state):
    path = Path(path)
    partial = path.with_name(path.name+".part")
    require(not path.exists() and not partial.exists(), "checkpoint output already exists")
    with partial.open("xb") as stream:
        torch.save(state, stream)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(partial, path)
    entry = {**identity(path), "file": path.name, "step": state["step"]}
    write_json(path.with_suffix(".identity.json"), entry)
    return entry


def read_checkpoint(path, expected_sha):
    path = Path(path).resolve()
    require(path.suffix == ".pt", "incomplete checkpoint path")
    marker = json.loads(path.with_suffix(".identity.json").read_bytes())
    require(marker["file"] == path.name and marker["sha256"] == expected_sha, "checkpoint marker/external identity")
    require(path.stat().st_size == marker["bytes"] and digest_file(path) == expected_sha, "checkpoint bytes")
    state = torch.load(path, map_location="cpu", weights_only=True)
    validate_state(state, state.get("identity"))
    require(marker["step"] == state["step"], "checkpoint marker step")
    return state, {**marker, "path": str(path)}


def run_training(model, optimizer, training, run_identity, runtime, output, evaluate,
                 until=None, resume=None, resume_sha=None, pad_id=151643, entry_owned=False):
    """All ranks call this; evaluation callback runs only on rank0 and never on the DDP wrapper."""
    output = Path(output)
    require(len(training) == run_identity["train_rows"] and len(training) % 16 == 0, "training size")
    require(run_identity["cohort"]["world_size"] == runtime.world, "world size")
    require(bool(resume) == bool(resume_sha), "resume requires an external SHA")
    target = run_identity["planned_steps"] if until is None else until
    require(type(target) is int and 0 < target <= run_identity["planned_steps"], "stop outside frozen budget")
    plain = model.module if hasattr(model, "module") else model
    order = GlobalOrder(len(training), run_identity["seed"])
    history, validation, previous, completed, targets, parent = [], [], [], 0, 0, None
    if resume:
        state, marker = read_checkpoint(resume, resume_sha)
        restore_state(state, run_identity, plain, optimizer, order, runtime)
        history, validation = copy.deepcopy(state["history"]), copy.deepcopy(state["validation"])
        previous = copy.deepcopy(state["previous_checkpoints"])+[marker]
        completed, targets = state["step"], state["target_presentations"]
        parent = marker
    require(target > completed, "resume must advance")
    if runtime.rank == 0:
        if entry_owned:
            require(output.is_dir() and {p.name for p in output.iterdir()} <=
                    {"entry.json", "entry-events.jsonl"} and (output/"entry.json").is_file(), "owned fresh entry directory")
        else:
            require(not output.exists(), "run output already exists")
            output.mkdir(parents=True)
        write_json(output/"identity.json", run_identity)
    runtime.barrier()
    model.train()
    started, updates, checkpoint_entries = time.perf_counter(), 0, previous.copy()
    if runtime.device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(runtime.device)

    def inspect(step):
        runtime.barrier()
        record = None
        if runtime.rank == 0:
            record = evaluate(plain, step, output/f"evaluation-{step:03}")
        records = runtime.gather(record)
        require(records[0] is not None and records[0]["step"] == step, "rank0 validation record")
        validation.append(records[0])
        runtime.barrier()

    def save(step):
        runtime.synchronize()
        gathered = runtime.gather(runtime.rng(order))
        require(len({r["order_digest"] for r in gathered}) == 1, "rank order mismatch before save")
        entry = None
        if runtime.rank == 0:
            state = {"schema": "lab122-public-full-state-v1", "identity": run_identity, "step": step,
                "weights": weight_payload(plain, run_identity["method"], step),
                "optimizer": clone_cpu(optimizer.state_dict()),
                "trainable_names": [n for n, p in plain.named_parameters() if p.requires_grad],
                "trainable_spec": [{"name": n, "shape": list(p.shape)} for n, p in plain.named_parameters() if p.requires_grad],
                "order": order.state(), "rank_rng": gathered, "history": copy.deepcopy(history),
                "validation": copy.deepcopy(validation), "sample_presentations": step*16,
                "target_presentations": targets, "previous_checkpoints": copy.deepcopy(checkpoint_entries)}
            validate_state(state, run_identity)
            entry = checkpoint(output/f"step-{step:03}.pt", state)
        entries = runtime.gather(entry)
        require(entries[0] is not None, "rank0 checkpoint")
        checkpoint_entries.append(entries[0])
        runtime.barrier()

    try:
        if not resume:
            inspect(0)
            save(0)
        for step in range(completed+1, target+1):
            runtime.synchronize()
            tick = time.perf_counter()
            indexes = order.next()
            examples = [training[i] for i in indexes]
            optimizer.zero_grad(set_to_none=True)
            metrics = backward_global_update(model, examples, runtime.rank, runtime.world, runtime.device, pad_id)
            norm = torch.nn.utils.clip_grad_norm_([p for p in plain.parameters() if p.requires_grad],
                                                  1.0, error_if_nonfinite=True, foreach=False)
            optimizer.step()
            updates += 1
            require(all(bool(torch.isfinite(p).all()) for p in plain.parameters() if p.requires_grad), "updated parameter nonfinite")
            total_nll = runtime.reduce_sum(metrics["local_nll_sum"])
            targets += metrics["global_target_tokens"]
            history.append({"step": step, "row_ids": [r["id"] for r in examples],
                            "global_target_tokens": metrics["global_target_tokens"],
                            "mean_nll": total_nll/metrics["global_target_tokens"], "grad_norm": float(norm)})
            runtime.synchronize()
            if runtime.rank == 0:
                append_json(output/"events.jsonl", {"phase": "update", "step": step,
                    "seconds": time.perf_counter()-tick, "actual_updates_in_process": updates,
                    "global_target_tokens": metrics["global_target_tokens"]})
            if step in run_identity["observe_steps"]:
                tick = time.perf_counter()
                inspect(step)
                if runtime.rank == 0:
                    append_json(output/"events.jsonl", {"phase": "validation", "step": step,
                                                       "seconds": time.perf_counter()-tick})
            if step in run_identity["observe_steps"] or step == target:
                tick = time.perf_counter()
                save(step)
                if runtime.rank == 0:
                    append_json(output/"events.jsonl", {"phase": "checkpoint", "step": step,
                        "seconds": time.perf_counter()-tick, "bytes": checkpoint_entries[-1]["bytes"]})
        resources = runtime.gather(runtime.resource())
        if runtime.rank == 0:
            result = {"schema": "lab122-public-run-v1", "status": "complete" if target == run_identity["planned_steps"] else "partial",
                "identity": run_identity, "step": target, "parent": parent,
                "actual_optimizer_updates": updates, "actual_sample_presentations": updates*16,
                "actual_target_presentations": sum(r["global_target_tokens"] for r in history[completed:]),
                "history": history, "validation": validation, "checkpoints": checkpoint_entries,
                "resources": resources, "seconds_including_evaluation_and_saves": time.perf_counter()-started,
                "currency_cost": None}
            write_json(output/"run.json", result)
        runtime.barrier()
        return {"step": target, "actual_updates": updates}
    except Exception as error:
        if output.exists():
            write_json(output/f"failure-rank-{runtime.rank}.json", {
                "error": repr(error), "actual_optimizer_updates": updates,
                "completed_history_steps": len(history), "rank": runtime.rank,
                "seconds": time.perf_counter()-started, "resume_from_complete_marked_checkpoint_only": True})
        raise
