"""Fixed decoder definitions, one checkpoint boundary, and a bounded observer."""
from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path
import sys
import weakref

import torch
from torch.utils.checkpoint import checkpoint, set_checkpoint_early_stop

ROOT = Path(__file__).resolve().parents[2]
DECODER_PATH = ROOT / "labs/28-transformer-block/decoder.py"
DECODER_SHA = "446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1"


def load_decoder():
    if hashlib.sha256(DECODER_PATH.read_bytes()).hexdigest() != DECODER_SHA:
        raise ValueError("fixed Lab28 source changed")
    spec = importlib.util.spec_from_file_location("lab68_fixed_decoder", DECODER_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)  # definitions; the old main is not called.
    return module


def clone_tree(value):
    if isinstance(value, torch.Tensor):
        return value.detach().clone()
    if isinstance(value, dict):
        return {key: clone_tree(item) for key, item in value.items()}
    if isinstance(value, list):
        return [clone_tree(item) for item in value]
    if isinstance(value, tuple):
        return tuple(clone_tree(item) for item in value)
    if value is None or type(value) in (str, bool, int, float):
        return value
    raise TypeError(f"unsupported evidence type: {type(value)}")


def model_state(model, optimizer):
    return {"model": clone_tree(model.state_dict()),
            "buffers": clone_tree(dict(model.named_buffers())),
            "gradients": {name: clone_tree(p.grad) for name, p in model.named_parameters()},
            "optimizer": clone_tree(optimizer.state_dict()),
            "training": model.training, "cpu_rng": torch.get_rng_state().clone()}


def make_model(decoder, config):
    model = decoder.TinyDecoder(decoder.Config(**config["model"])).train()
    options = dict(config["optimizer"])
    options["betas"] = tuple(options["betas"])
    return model, torch.optim.AdamW(model.parameters(), **options)


def restore_initial(model, optimizer, saved):
    model.load_state_dict(saved["model"], strict=True)
    buffers = dict(model.named_buffers())
    if buffers.keys() != saved["buffers"].keys() or any(
            not torch.equal(buffers[name], saved["buffers"][name]) for name in buffers):
        raise ValueError("reconstructed buffers differ from the common initial state")
    optimizer.load_state_dict(clone_tree(saved["optimizer"]))
    for name, parameter in model.named_parameters():
        parameter.grad = clone_tree(saved["gradients"][name])
    model.train(saved["training"])
    # Construction/loading happens first. Restore the actual CPU RNG last.
    torch.set_rng_state(saved["cpu_rng"])


def tensor_metadata(tensor):
    storage = tensor.untyped_storage()
    return {"shape": list(tensor.shape), "dtype": str(tensor.dtype),
            "device": str(tensor.device), "stride": list(tensor.stride()),
            "storage_offset": tensor.storage_offset(), "numel": tensor.numel(),
            "element_size": tensor.element_size(),
            "logical_bytes": tensor.numel() * tensor.element_size(),
            "storage_data_ptr": storage.data_ptr(), "storage_nbytes": storage.nbytes()}


def storage_key(metadata):
    return (metadata["device"], metadata["storage_data_ptr"], metadata["storage_nbytes"])


class OuterSavedObserver:
    """Only the outer hooks: checkpoint's inner hooks intentionally override them.

    Records contain scalars/metadata. The graph holds each returned detached
    Tensor; this observer keeps only a weak reference to that packed object.
    """
    def __init__(self, record, progress):
        self.record, self.progress = record, progress
        self.references = []

    def pack(self, tensor):
        packed = tensor.detach()
        row = {"slot": len(self.record["pack_history"]),
               "stage": self.progress["stage"], **tensor_metadata(tensor)}
        self.record["pack_history"].append(row)
        self.references.append(weakref.ref(packed))
        return packed

    def unpack(self, packed):
        self.record["unpack_history"].append(
            {"stage": self.progress["stage"], **tensor_metadata(packed)})
        return packed

    def observe_forward_end(self, named):
        sample = self.record["at_F"]
        sample.update(status="collecting", reachable_slots=[], dead_slots=[],
                      empty_storage_slots=[], storage_groups=[], named_objects=[])
        # These temporary strong references exist only during this one sample.
        live = []
        for slot, reference in enumerate(self.references):
            packed = reference()
            if packed is None:
                sample["dead_slots"].append(slot)
            else:
                live.append((slot, packed))
        aliases = {}
        for name, tensor in named.items():
            metadata = tensor_metadata(tensor)
            sample["named_objects"].append({"name": name, **metadata})
            if metadata["storage_nbytes"] > 0:
                aliases.setdefault(storage_key(metadata), []).append(name)
        groups = {}
        for slot, packed in live:
            metadata = tensor_metadata(packed)
            sample["reachable_slots"].append({"slot": slot, **metadata})
            if metadata["storage_nbytes"] == 0:
                # A zero address is not evidence that distinct empty objects alias.
                sample["empty_storage_slots"].append(slot)
                continue
            key = storage_key(metadata)
            if key not in groups:
                group = {"device": key[0], "storage_data_ptr": key[1],
                         "storage_nbytes": key[2], "slots": [],
                         "also_named_by": sorted(aliases.get(key, []))}
                groups[key] = group
                sample["storage_groups"].append(group)
            groups[key]["slots"].append(slot)
        sample.update(
            historical_slot_count=len(self.record["pack_history"]),
            historical_logical_bytes=sum(x["logical_bytes"] for x in self.record["pack_history"]),
            reachable_slot_count=len(live),
            reachable_logical_bytes=sum(x["logical_bytes"] for x in sample["reachable_slots"]),
            reachable_storage_bytes=sum(x["storage_nbytes"] for x in sample["storage_groups"]),
            status="complete")
        # No packed Tensor, storage object, or named Tensor enters the report.
        # The temporary live/named references disappear when this method returns.


def forward_and_loss(model, ids, targets, language_loss, use_checkpoint, record, progress):
    observer = OuterSavedObserver(record["observation"], progress)

    def region(value):
        events = record["region_events"]
        phase = progress["math_phase"]
        events.append({"event": "region_enter", "phase": phase})
        for index, block in enumerate(model.blocks):
            events.append({"event": "block_enter", "block": index, "phase": phase})
            value = block(value)
            events.append({"event": "block_return", "block": index, "phase": phase})
        events.append({"event": "region_return", "phase": phase})
        return value

    record["counts"]["original_forward"]["attempted"] += 1
    with torch.autograd.graph.saved_tensors_hooks(observer.pack, observer.unpack):
        progress["stage"] = "embedding"
        boundary_input = model.embed(ids)
        progress["stage"] = "blocks"
        if use_checkpoint:
            with set_checkpoint_early_stop(True):
                block_output = checkpoint(region, boundary_input, use_reentrant=False,
                    preserve_rng_state=True, determinism_check="default", debug=False)
        else:
            block_output = region(boundary_input)
        progress["stage"] = "final_norm_and_head"
        logits = model.head(model.final_norm(block_output))
        record["counts"]["original_forward"]["completed"] += 1
        progress["stage"] = "loss"
        record["counts"]["loss"]["attempted"] += 1
        loss = language_loss(logits, targets)
        record["counts"]["loss"]["completed"] += 1
    progress["stage"] = "forward_end_observation_before_evidence_clone"
    named = {**{f"parameter.{name}": p for name, p in model.named_parameters()},
             **{f"buffer.{name}": b for name, b in model.named_buffers()},
             "ids": ids, "targets": targets, "boundary_input": boundary_input,
             "block_output": block_output, "logits": logits, "loss": loss}
    observer.observe_forward_end(named)
    # Only now may the caller create evidence clones; no new model evaluation.
    return logits, loss, observer
