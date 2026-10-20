"""Direct ordinary-Linear LoRA for fixed Qwen3; no PEFT dependency or implicit download."""
from pathlib import Path
import math
import torch
from torch import nn
from torch.nn import functional as F
from task_v1 import load_json, require
from public_protocol_v1 import verify_assets, runtime_versions

HERE = Path(__file__).resolve().parent
TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


class DirectLoRA(nn.Module):
    def __init__(self, base, rank, alpha, generator, initialize=True):
        super().__init__()
        require(type(base) is nn.Linear and base.bias is None, "bias-free ordinary Qwen Linear required")
        self.base = base
        self.base.requires_grad_(False)
        self.scale = alpha/rank
        self.lora_A = nn.Parameter(torch.empty(rank, base.in_features, dtype=base.weight.dtype, device=base.weight.device))
        self.lora_B = nn.Parameter(torch.empty(base.out_features, rank, dtype=base.weight.dtype, device=base.weight.device))
        if initialize:
            require(base.weight.device.type == "cpu", "initialize adapter on CPU before moving model")
            with torch.no_grad():
                self.lora_A.uniform_(-1/math.sqrt(base.in_features), 1/math.sqrt(base.in_features), generator=generator)
                self.lora_B.zero_()

    def forward(self, x):
        return self.base(x) + self.scale*F.linear(F.linear(x, self.lora_A), self.lora_B)


def attach_lora(model, seed, initialize=True):
    model.requires_grad_(False)
    generator = torch.Generator(device="cpu").manual_seed(seed+200003)
    matched = []
    for name, module in list(model.named_modules()):
        if name.rsplit(".", 1)[-1] in TARGETS:
            parent, child = name.rsplit(".", 1)
            require(type(module) is nn.Linear, "target module type")
            setattr(model.get_submodule(parent), child, DirectLoRA(module, 8, 16, generator, initialize))
            matched.append({"name": name, "out": module.out_features, "in": module.in_features,
                            "adapter_parameters": 8*(module.out_features+module.in_features)})
    require(len(matched) == 7*model.config.num_hidden_layers, "all seven matrices per layer must match")
    expected = sum(r["adapter_parameters"] for r in matched)
    require(sum(p.numel() for p in model.parameters() if p.requires_grad) == expected, "trainable parameter inventory")
    return matched


def architecture_inventory(model):
    require(model.lm_head.weight is model.model.embed_tokens.weight, "tied embedding object identity")
    return {"unique_parameters": sum(p.numel() for p in model.parameters()),
            "trainable_parameters": sum(p.numel() for p in model.parameters() if p.requires_grad),
            "tied_embedding": True, "layers": model.config.num_hidden_layers}


def build_model(directory, method, seed):
    require(method in ("full", "lora"), "method")
    runtime_versions()
    verify_assets(directory, weights=True)
    from transformers import Qwen3ForCausalLM
    model = Qwen3ForCausalLM.from_pretrained(str(directory), local_files_only=True,
        trust_remote_code=False, dtype=torch.float32, attn_implementation="eager", device_map=None)
    model.config.use_cache = False
    base = architecture_inventory(model)
    require(base["unique_parameters"] == 596049920, "loaded base unique parameter count")
    matched = attach_lora(model, seed) if method == "lora" else []
    if method == "full":
        model.requires_grad_(True)
    inventory = architecture_inventory(model)
    require(inventory["trainable_parameters"] == (5046272 if method == "lora" else 596049920),
            "final trainable count")
    return model, {"base": base, "final": inventory, "matched_modules": matched,
                   "adapter_format": "lab122-direct-lora-v1" if method == "lora" else None}


def optimizer_for(model, learning_rate, config):
    return torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],
        lr=learning_rate, betas=tuple(config["betas"]), eps=config["eps"],
        weight_decay=config["weight_decay"], foreach=False, fused=False)
