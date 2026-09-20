"""An original, untrained CPU decoder for inspecting shapes and dependencies.

No downloaded weights, tokenizer, optimizer or external data are used.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
import platform

import torch
from torch import nn
from torch.nn import functional as F

DTYPE = torch.float64
SEED = 20260920
TOKENS = ("<bos>", "我", "你", "学", "AI", "。", "<eos>")


def configure_cpu(seed: int = SEED) -> None:
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)


@dataclass(frozen=True)
class Config:
    vocab_size: int = len(TOKENS)
    context: int = 8
    width: int = 8
    heads: int = 2
    hidden: int = 32
    layers: int = 2
    eps: float = 1e-5
    tie_weights: bool = False

    def __post_init__(self) -> None:
        for name in ("vocab_size", "context", "width", "heads", "hidden", "layers"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if self.width % self.heads:
            raise ValueError("width must be divisible by heads")
        if not math.isfinite(self.eps) or self.eps <= 0:
            raise ValueError("eps must be finite and positive")


def manual_layer_norm(x: torch.Tensor, eps: float = 1e-5) -> torch.Tensor:
    """No learned affine transform; only the last axis is normalized."""
    mean = x.mean(dim=-1, keepdim=True)
    variance = ((x - mean) ** 2).mean(dim=-1, keepdim=True)
    return (x - mean) / torch.sqrt(variance + eps)


def manual_rms_norm(x: torch.Tensor, eps: float = 1e-5) -> torch.Tensor:
    return x / torch.sqrt((x * x).mean(dim=-1, keepdim=True) + eps)


class CausalAttention(nn.Module):
    def __init__(self, config: Config):
        super().__init__()
        self.heads = config.heads
        self.qkv = nn.Linear(config.width, 3 * config.width)
        self.out = nn.Linear(config.width, config.width)
        allowed = torch.ones(config.context, config.context, dtype=torch.bool).tril()
        self.register_buffer("allowed", allowed, persistent=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, time, width = x.shape
        head_width = width // self.heads
        q, k, v = self.qkv(x).chunk(3, dim=-1)
        q = q.reshape(batch, time, self.heads, head_width).transpose(1, 2)
        k = k.reshape(batch, time, self.heads, head_width).transpose(1, 2)
        v = v.reshape(batch, time, self.heads, head_width).transpose(1, 2)
        scores = (q @ k.transpose(-2, -1)) / math.sqrt(head_width)
        scores = scores.masked_fill(~self.allowed[:time, :time], -torch.inf)
        weights = F.softmax(scores, dim=-1)
        joined = (weights @ v).transpose(1, 2).contiguous().reshape(batch, time, width)
        return self.out(joined)


class FeedForward(nn.Module):
    def __init__(self, width: int, hidden: int):
        super().__init__()
        self.up = nn.Linear(width, hidden)
        self.down = nn.Linear(hidden, width)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.down(F.gelu(self.up(x), approximate="none"))


class DecoderBlock(nn.Module):
    def __init__(self, config: Config):
        super().__init__()
        self.norm1 = nn.LayerNorm(config.width, eps=config.eps)
        self.attention = CausalAttention(config)
        self.norm2 = nn.LayerNorm(config.width, eps=config.eps)
        self.ffn = FeedForward(config.width, config.hidden)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.attention(self.norm1(x))
        x = x + self.ffn(self.norm2(x))
        return x


class TinyDecoder(nn.Module):
    """Learned absolute positions, pre-norm blocks, final norm, raw logits."""
    def __init__(self, config: Config = Config()):
        super().__init__()
        self.config = config
        self.token_embedding = nn.Embedding(config.vocab_size, config.width)
        self.position_embedding = nn.Embedding(config.context, config.width)
        self.blocks = nn.ModuleList(DecoderBlock(config) for _ in range(config.layers))
        self.final_norm = nn.LayerNorm(config.width, eps=config.eps)
        self.head = nn.Linear(config.width, config.vocab_size, bias=False)
        # Initialize each distinct parameter once; this is a teaching convention.
        for module in self.modules():
            if isinstance(module, (nn.Linear, nn.Embedding)):
                nn.init.normal_(module.weight, mean=0.0, std=0.1)
                if isinstance(module, nn.Linear) and module.bias is not None:
                    nn.init.zeros_(module.bias)
        if config.tie_weights:
            self.head.weight = self.token_embedding.weight
        self.to(device="cpu", dtype=DTYPE)

    def embed(self, ids: torch.Tensor) -> torch.Tensor:
        if ids.ndim != 2 or ids.dtype != torch.long or ids.device.type != "cpu":
            raise ValueError("ids must be a CPU long tensor of shape [batch, time]")
        batch, time = ids.shape
        if not batch or not 1 <= time <= self.config.context:
            raise ValueError("empty batch or time outside the context limit")
        if torch.any(ids < 0) or torch.any(ids >= self.config.vocab_size):
            raise ValueError("token id outside vocabulary")
        positions = torch.arange(time, device=ids.device)
        return self.token_embedding(ids) + self.position_embedding(positions)

    def forward_hidden(self, x: torch.Tensor) -> torch.Tensor:
        """Input already includes position vectors; useful for gradient probes."""
        if (x.ndim != 3 or x.shape[-1] != self.config.width
                or not 1 <= x.shape[1] <= self.config.context or not x.shape[0]):
            raise ValueError("hidden shape must be [batch, time <= context, width]")
        if x.device.type != "cpu" or x.dtype != DTYPE:
            raise ValueError("this arithmetic lab uses CPU float64 hidden states")
        for block in self.blocks:
            x = block(x)
        return self.head(self.final_norm(x))

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        return self.forward_hidden(self.embed(ids))


def make_batch() -> tuple[torch.Tensor, torch.Tensor]:
    # Two original symbolic sequences. There is no automatic string tokenizer.
    sequences = torch.tensor([[0, 1, 3, 4, 6], [0, 2, 3, 4, 6]], dtype=torch.long)
    return sequences[:, :-1].clone(), sequences[:, 1:].clone()


def language_loss(logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    """Targets have ALREADY been shifted by the caller; -100 is ignored."""
    if logits.ndim != 3 or targets.shape != logits.shape[:-1] or targets.dtype != torch.long:
        raise ValueError("expected logits [B,T,V] and long targets [B,T]")
    valid = targets != -100
    if not torch.any(valid):
        raise ValueError("no valid target tokens")
    if torch.any(targets[valid] < 0) or torch.any(targets[valid] >= logits.shape[-1]):
        raise ValueError("target outside vocabulary")
    return F.cross_entropy(logits.reshape(-1, logits.shape[-1]), targets.reshape(-1), ignore_index=-100)


def parameter_budget(config: Config) -> dict[str, int]:
    c, m = config.width, config.hidden
    attention = 4 * c * c + 4 * c
    ffn = 2 * c * m + m + c
    norms = 4 * c
    return {"token_embedding": config.vocab_size * c,
            "position_embedding": config.context * c,
            "attention_per_block": attention, "ffn_per_block": ffn,
            "norms_per_block": norms, "blocks": config.layers * (attention + ffn + norms),
            "final_norm": 2 * c,
            "extra_output_head": 0 if config.tie_weights else config.vocab_size * c}


def run() -> dict:
    configure_cpu()
    config = Config()
    model = TinyDecoder(config).eval()
    ids, targets = make_batch()
    original_parameters = {name: p.detach().clone() for name, p in model.named_parameters()}
    logits = model(ids)
    loss = language_loss(logits, targets)
    loss.backward()
    gradients = {name: float(p.grad.norm()) for name, p in model.named_parameters()}
    unchanged = all(torch.equal(p, original_parameters[name]) for name, p in model.named_parameters())
    changed = ids.clone()
    changed[0, 3] = 5
    with torch.no_grad():
        changed_logits = model(changed)
        prefix_error = float((logits[0, :3] - changed_logits[0, :3]).abs().max())
        changed_position_error = float((logits[0, 3] - changed_logits[0, 3]).abs().max())
        shorter_error = float((model(ids[:, :3]) - logits[:, :3]).abs().max())
    hidden = model.embed(ids).detach().requires_grad_()
    hidden_gradient, = torch.autograd.grad(model.forward_hidden(hidden)[0, 1, 4], hidden)
    x = torch.tensor([1.0, 2.0, 3.0], dtype=DTYPE)
    ln = manual_layer_norm(x)
    rms = manual_rms_norm(x)
    wrong_before = torch.tensor([[[1., 2., 3.], [4., 5., 6.]]], dtype=DTYPE)
    wrong_after = wrong_before.clone()
    wrong_after[0, 1, 2] = 60.
    wrong_error = float((F.layer_norm(wrong_before, (2, 3))[0, 0]
                         - F.layer_norm(wrong_after, (2, 3))[0, 0]).abs().max())
    zero_block = DecoderBlock(config).to(dtype=DTYPE).eval()
    with torch.no_grad():
        for projection in (zero_block.attention.out, zero_block.ffn.down):
            projection.weight.zero_()
            projection.bias.zero_()
    probe = torch.arange(16, dtype=DTYPE).reshape(1, 2, 8) / 8
    pre_error = float((zero_block(probe) - probe).detach().abs().max())
    post = F.layer_norm(F.layer_norm(probe, (8,)), (8,))
    budget = parameter_budget(config)
    actual = sum(p.numel() for p in model.parameters())
    calculated = sum(budget[key] for key in ("token_embedding", "position_embedding", "blocks", "final_norm", "extra_output_head"))
    tied = TinyDecoder(Config(tie_weights=True))
    scalar = torch.tensor(2.0, dtype=DTYPE, requires_grad=True)
    cancel_gradient, = torch.autograd.grad(scalar + (-scalar), scalar)
    return {
        "kind": "untrained CPU arithmetic and dependency checks; no optimizer updates",
        "reproduction": {"python": platform.python_version(), "torch": torch.__version__, "dtype": "float64",
                         "device": "cpu", "seed": SEED, "threads": torch.get_num_threads(),
                         "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        "config": asdict(config), "tokens": TOKENS,
        "normalization": {"input": x.tolist(), "eps": config.eps, "layernorm": ln.tolist(),
                          "layernorm_variance": float(ln.var(correction=0)), "rmsnorm": rms.tolist(),
                          "layernorm_after_shift": manual_layer_norm(x + 10).tolist(),
                          "rmsnorm_after_shift": manual_rms_norm(x + 10).tolist(),
                          "wrong_time_axis_past_difference": wrong_error},
        "residual": {"zero_branches_prenorm_identity_error": pre_error,
                     "zero_branches_postnorm_identity_error": float((post - probe).abs().max()),
                     "derivative_at_F_equals_minus_x": float(cancel_gradient)},
        "batch": {"ids": ids.tolist(), "targets_already_shifted": targets.tolist(),
                  "hidden_shape": list(model.embed(ids).shape), "logits_shape": list(logits.shape),
                  "valid_targets": targets.numel(), "mean_nll_nats": float(loss.detach()),
                  "first_position_logits": logits[0, 0].detach().tolist(), "uniform_nll_nats": math.log(config.vocab_size)},
        "causality": {"earlier_logits_max_difference": prefix_error,
                      "changed_position_max_difference": changed_position_error,
                      "shorter_prefix_max_difference": shorter_error,
                      "future_hidden_gradient_max": float(hidden_gradient[0, 2:].abs().max()),
                      "other_sample_hidden_gradient_max": float(hidden_gradient[1].abs().max()),
                      "accessible_hidden_gradient_norm": float(hidden_gradient[0, :2].norm())},
        "parameters": {"budget": budget, "formula_total": calculated, "actual_unique_total": actual,
                       "tied_unique_total": sum(p.numel() for p in tied.parameters()),
                       "backward_left_parameters_unchanged": unchanged, "gradient_norms": gradients},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "runs/default")
    args = parser.parse_args()
    report = run()
    args.out.mkdir(parents=True, exist_ok=True)
    destination = args.out / "report.json"
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
