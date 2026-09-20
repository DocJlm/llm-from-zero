"""The same small update, with optional diagnostic labels; no entry point."""
from __future__ import annotations

from contextlib import nullcontext
import hashlib
import importlib.util
from pathlib import Path
import sys

import torch

ROOT = Path(__file__).resolve().parents[2]
DECODER_PATH = ROOT / "labs/28-transformer-block/decoder.py"
DECODER_SHA = "446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1"


def load_decoder():
    """Import definitions only after checking the original, unchanged file."""
    if hashlib.sha256(DECODER_PATH.read_bytes()).hexdigest() != DECODER_SHA:
        raise ValueError("Lab28 decoder identity changed")
    spec = importlib.util.spec_from_file_location("lab67_fixed_decoder", DECODER_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses needs this during import.
    spec.loader.exec_module(module)
    return module


def make_model(decoder, config):
    model = decoder.TinyDecoder(decoder.Config(**config["model"])).train()
    options = dict(config["optimizer"])
    options["betas"] = tuple(options["betas"])
    optimizer = torch.optim.AdamW(model.parameters(), **options)
    return model, optimizer


def make_batch(sequences):
    data = torch.tensor(sequences, dtype=torch.long, device="cpu")
    return data[:, :-1].clone().contiguous(), data[:, 1:].clone().contiguous()


def new_counts():
    return {name: {"attempted": 0, "completed": 0}
            for name in ("update", "forward", "loss", "backward", "optimizer")}


def update(model, optimizer, ids, targets, language_loss, counts, current,
           *, annotations=False):
    """Return None after output cleanup. No loss.item() or output retention.

    Small counter/context overhead is shared by all updates. Only the diagnostic
    branch creates record_function ranges; it is not a speed sample.
    """
    def scope(name):
        return torch.profiler.record_function(name) if annotations else nullcontext()

    counts["update"]["attempted"] += 1
    with scope("update"):
        current["stage"] = "zero_grad"
        with scope("zero_grad"):
            optimizer.zero_grad(set_to_none=True)
        current["stage"] = "forward"
        counts["forward"]["attempted"] += 1
        with scope("forward"):
            logits = model(ids)
        counts["forward"]["completed"] += 1
        current["stage"] = "loss"
        counts["loss"]["attempted"] += 1
        with scope("loss"):
            loss = language_loss(logits, targets)
        counts["loss"]["completed"] += 1
        current["stage"] = "backward"
        counts["backward"]["attempted"] += 1
        with scope("backward"):
            loss.backward()
        counts["backward"]["completed"] += 1
        current["stage"] = "optimizer"
        counts["optimizer"]["attempted"] += 1
        with scope("optimizer"):
            optimizer.step()
        counts["optimizer"]["completed"] += 1
        current["stage"] = "output_cleanup"
        del logits, loss
    counts["update"]["completed"] += 1
    current["stage"] = "returned"
    return None


def clone_tree(value):
    """Keep raw Tensor values and container types, without a computation graph."""
    if isinstance(value, torch.Tensor):
        return value.detach().clone()
    if isinstance(value, dict):
        return {key: clone_tree(item) for key, item in value.items()}
    if isinstance(value, list):
        return [clone_tree(item) for item in value]
    if isinstance(value, tuple):
        return tuple(clone_tree(item) for item in value)
    if value is None or type(value) in (bool, int, float, str):
        return value
    raise TypeError(f"unsupported state value: {type(value)}")


def snapshot(model, optimizer, ids, targets, step, config, sources):
    return {
        "schema": "lab67-state-v1", "step": step, "config": config,
        "sources": sources, "model": clone_tree(model.state_dict()),
        "buffers": clone_tree(dict(model.named_buffers())),
        "gradients": {name: clone_tree(p.grad) for name, p in model.named_parameters()},
        "training": model.training, "optimizer": clone_tree(optimizer.state_dict()),
        "cpu_rng": torch.get_rng_state().clone(),
        "ids": ids.clone(), "targets": targets.clone(),
    }


def differences(left, right, path="state"):
    """Exact value/dtype/shape check; no new model calls or gradients."""
    if isinstance(left, torch.Tensor):
        same = (isinstance(right, torch.Tensor) and left.dtype == right.dtype
                and left.device == right.device and left.shape == right.shape
                and torch.equal(left, right))
        return [] if same else [path]
    if type(left) is not type(right):
        return [path + ":type"]
    if isinstance(left, dict):
        if left.keys() != right.keys():
            return [path + ":keys"]
        return [issue for key in left
                for issue in differences(left[key], right[key], f"{path}.{key}")]
    if isinstance(left, (list, tuple)):
        if len(left) != len(right):
            return [path + ":length"]
        return [issue for i, (a, b) in enumerate(zip(left, right))
                for issue in differences(a, b, f"{path}[{i}]")]
    return [] if left == right else [path]


def restore(decoder, saved, config, sources, ids, targets):
    if (saved["schema"] != "lab67-state-v1" or saved["step"] != 3
            or saved["config"] != config or saved["sources"] != sources):
        raise ValueError("S3 identity mismatch")
    if differences(saved["ids"], ids) or differences(saved["targets"], targets):
        raise ValueError("S3 input identity mismatch")
    model, optimizer = make_model(decoder, config)
    model.load_state_dict(saved["model"], strict=True)
    if differences(saved["buffers"], dict(model.named_buffers())):
        raise ValueError("reconstructed nonpersistent buffers differ")
    optimizer.load_state_dict(saved["optimizer"])
    for name, parameter in model.named_parameters():
        parameter.grad = clone_tree(saved["gradients"][name])
    model.train(saved["training"])
    torch.set_rng_state(saved["cpu_rng"])
    return model, optimizer
