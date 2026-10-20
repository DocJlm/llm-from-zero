"""Reuse the locked original decoder and add explicit low-rank linear updates."""
from pathlib import Path
import hashlib
import importlib.util
import math
import torch
from torch import nn
from torch.nn import functional as F
from task_v1 import load_json, require

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCK = load_json((HERE / "source-lock-v1.json").read_bytes())["original_model_reference"]
SOURCE = ROOT / LOCK["path"]
require(hashlib.sha256(SOURCE.read_bytes()).hexdigest() == LOCK["sha256"], "original decoder source identity")
spec = importlib.util.spec_from_file_location("lab122_locked_decoder", SOURCE)
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
Decoder = original.Decoder


class LowRankLinear(nn.Module):
    def __init__(self, base, rank, alpha, generator):
        super().__init__()
        require(type(base) is nn.Linear and rank > 0, "ordinary Linear and positive rank")
        self.base = base
        self.base.requires_grad_(False)
        self.scale = alpha / rank
        self.lora_A = nn.Parameter(torch.empty(rank, base.in_features, dtype=base.weight.dtype))
        self.lora_B = nn.Parameter(torch.zeros(base.out_features, rank, dtype=base.weight.dtype))
        with torch.no_grad():
            # Same bound as Kaiming-uniform(a=sqrt(5)); use an independent generator.
            self.lora_A.uniform_(-1 / math.sqrt(base.in_features), 1 / math.sqrt(base.in_features), generator=generator)

    def forward(self, x):
        return self.base(x) + self.scale * F.linear(F.linear(x, self.lora_A), self.lora_B)


def adapt(model, plan, seed):
    model.requires_grad_(False)
    generator = torch.Generator(device="cpu").manual_seed(seed)
    matched = []
    for name, module in list(model.named_modules()):
        if name.rsplit(".", 1)[-1] in plan["targets"]:
            require(type(module) is nn.Linear, "LoRA target type")
            parent_name, child = name.rsplit(".", 1)
            parent = model.get_submodule(parent_name)
            setattr(parent, child, LowRankLinear(module, plan["rank"], plan["alpha"], generator))
            matched.append({"name": name, "in": module.in_features, "out": module.out_features})
    require(len(matched) == 8, "expected four target matrices in each of two layers")
    count = sum(p.numel() for p in model.parameters() if p.requires_grad)
    require(count == plan["expected_trainable_parameters"], "LoRA parameter count")
    return matched


def base_weights(model):
    return {name.replace(".base.", "."): value.detach().clone()
            for name, value in model.state_dict().items()
            if not name.endswith((".lora_A", ".lora_B"))}


def tensor_digest(state):
    digest = hashlib.sha256()
    for name, tensor in sorted(state.items()):
        tensor = tensor.detach().cpu().contiguous()
        digest.update(name.encode() + b"\0")
        digest.update(str(tensor.dtype).encode() + b"\0")
        digest.update(str(list(tensor.shape)).encode() + b"\0")
        digest.update(tensor.numpy().tobytes())
    return digest.hexdigest()
