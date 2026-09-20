"""Original CPU mechanisms for Lab 40; no pretrained model or upstream execution."""
from __future__ import annotations

from dataclasses import dataclass
import math
import torch
from torch import nn
from torch.nn import functional as F


def rms(x: torch.Tensor, eps: float = 1e-6) -> torch.Tensor:
    """Unscaled RMS normalization in the input dtype (not HF's fp32 cast)."""
    if eps <= 0 or not math.isfinite(eps):
        raise ValueError("eps must be finite and positive")
    return x / torch.sqrt(x.square().mean(-1, keepdim=True) + eps)


def merge_rgb(image: torch.Tensor, patch: int = 2, group: int = 3):
    """CHW RGB -> row-major large patches, flattening each patch as (row,col,RGB)."""
    if image.ndim != 3 or image.shape[0] != 3:
        raise ValueError("expected an RGB tensor [3,H,W]")
    if type(patch) is not int or type(group) is not int or min(patch, group) < 1:
        raise ValueError("patch and group must be positive integers")
    _, height, width = image.shape
    side = patch * group
    if not height or not width or height % side or width % side:
        raise ValueError("H and W must be positive multiples of patch*group")
    small = image.unfold(1, patch, patch).unfold(2, patch, patch)
    small = small.permute(1, 2, 3, 4, 0)  # small_y,small_x,pixel_y,pixel_x,channel
    gy, gx = height // side, width // side
    nested = small.reshape(gy, group, gx, group, patch, patch, 3)
    blocks = nested.permute(0, 2, 1, 4, 3, 5, 6)
    merged = blocks.reshape(gy * gx, side * side * 3)
    yy, xx = torch.meshgrid(torch.arange(gy), torch.arange(gx), indexing="ij")
    xy = torch.stack((xx, yy), -1).reshape(-1, 2).to(image.device)
    return merged, xy


class TinyVision(nn.Module):
    """Small raw-patch input chain; no image encoder or language-model backbone."""
    def __init__(self, patch_dim=108, width=6, output_dim=5, positions=4):
        super().__init__()
        self.ln1 = nn.LayerNorm(patch_dim, dtype=torch.float64)
        self.patch_linear = nn.Linear(patch_dim, width, dtype=torch.float64)
        self.ln2 = nn.LayerNorm(width, dtype=torch.float64)
        self.position = nn.Parameter(torch.zeros(positions, 2, width, dtype=torch.float64))
        self.ln3 = nn.LayerNorm(width, dtype=torch.float64)
        self.output_linear = nn.Linear(width, output_dim, bias=False, dtype=torch.float64)
        # Explicit synthetic weights, including nonzero bias; independent of random seeds.
        with torch.no_grad():
            for index, (name, parameter) in enumerate(self.named_parameters()):
                if name.endswith("weight") and parameter.ndim == 1:
                    parameter.copy_(torch.linspace(.8, 1.2, parameter.numel()))
                else:
                    values = torch.arange(parameter.numel(), dtype=torch.float64)
                    parameter.copy_((.15 * torch.sin(values * .37 + index)).reshape(parameter.shape))

    def forward(self, patches, xy):
        if patches.ndim != 2 or xy.shape != (len(patches), 2):
            raise ValueError("expected patches [N,P] and xy [N,2]")
        if xy.dtype != torch.long:
            raise ValueError("xy must use integer coordinates")
        padding = (xy == -1).all(-1)
        valid = (xy >= 0).all(-1) & (xy < len(self.position)).all(-1)
        if not bool((padding | valid).all()):
            raise ValueError("coordinates must be valid, or both -1 for padding")
        safe = xy.clamp(min=0)
        positional = self.position[safe[:, 0], 0] + self.position[safe[:, 1], 1]
        positional = positional * valid[:, None]
        h = self.ln2(self.patch_linear(self.ln1(patches)))
        h = self.ln3(h + positional)
        all_embeddings = self.output_linear(rms(h))
        return all_embeddings, valid


def frame_audio(waveforms: list[torch.Tensor], sampling_rate: int = 16000, frame_size: int = 640):
    """Pad within the last valid frame, then pad whole frames across a batch.

    Empty waveform -> zero valid frames. A nonempty batch is required.
    This tutorial API rejects other sample rates; it does not resample.
    """
    if sampling_rate != 16000:
        raise ValueError("provide audio already sampled at 16000 Hz; no resampler here")
    if type(frame_size) is not int or frame_size < 1 or not waveforms:
        raise ValueError("positive integer frame_size and a nonempty batch are required")
    first = waveforms[0]
    if any(w.ndim != 1 or not w.is_floating_point() or w.device.type != "cpu" for w in waveforms):
        raise ValueError("waveforms must be one-dimensional floating CPU tensors")
    if any(w.dtype != first.dtype for w in waveforms):
        raise ValueError("waveforms must have the same dtype")
    counts = [(w.numel() + frame_size - 1) // frame_size for w in waveforms]
    largest = max(counts)
    rows = [F.pad(w, (0, largest * frame_size - w.numel())).reshape(largest, frame_size)
            for w in waveforms]
    mask = torch.arange(largest)[None, :] < torch.tensor(counts)[:, None]
    return torch.stack(rows), mask


def project_audio(frames, projection):
    """[...,640] @ [640,D] -> [...,D], with unscaled RMS first."""
    if frames.shape[-1] != projection.shape[0] or projection.ndim != 2:
        raise ValueError("frame width and projection input width must match")
    return rms(frames) @ projection


def rotary_indices(width: int, fraction: float):
    if type(width) is not int or width < 2 or width % 2:
        raise ValueError("head width must be positive and even")
    if not math.isfinite(fraction) or not 0 <= fraction <= 1:
        raise ValueError("fraction must be in [0,1]")
    pairs_float = width * fraction / 2
    pairs = round(pairs_float)
    if not math.isclose(pairs_float, pairs, abs_tol=1e-12):
        raise ValueError("fraction must select an integer number of rotary pairs")
    return torch.cat((torch.arange(pairs), torch.arange(width // 2, width // 2 + pairs)))


def partial_rope(x, positions, fraction=.25, base=1_000_000.):
    """[T,D] half-paired RoPE. Frequency denominator remains full D."""
    if x.ndim != 2 or positions.shape != (len(x),):
        raise ValueError("expected x [T,D] and positions [T]")
    if not math.isfinite(base) or base <= 0:
        raise ValueError("base must be finite and positive")
    width = x.shape[-1]
    indices = rotary_indices(width, fraction)
    pairs = len(indices) // 2
    freq = base ** (-2 * torch.arange(pairs, dtype=x.dtype) / width)
    angle = positions[:, None] * freq[None]
    angle = F.pad(angle, (0, width // 2 - pairs))
    first, second = x.chunk(2, -1)
    return torch.cat((first * angle.cos() - second * angle.sin(),
                      second * angle.cos() + first * angle.sin()), -1)


def tied_kv(raw, scale, positions, fraction=.25):
    if scale.shape != (raw.shape[-1],):
        raise ValueError("scale must have one entry per head coordinate")
    value = rms(raw)
    key = partial_rope(value * scale, positions, fraction)
    return key, value


def pack_kv(key, value, fraction=.25):
    if key.shape != value.shape or key.ndim != 2:
        raise ValueError("key and value must have equal [T,D] shapes")
    idx = rotary_indices(key.shape[-1], fraction)
    return torch.cat((value, key[:, idx]), -1)  # allocated compact representation


def unpack_kv(compact, scale, fraction=.25):
    width = len(scale)
    idx = rotary_indices(width, fraction)
    if compact.ndim != 2 or compact.shape[-1] != width + len(idx):
        raise ValueError("invalid compact KV width")
    value = compact[:, :width]  # view retains the compact tensor's storage
    key = value * scale       # allocates a complete reconstructed key
    key = key.scatter(1, idx[None].expand(len(key), -1), compact[:, width:])
    return key, value


def causal_attention(query, key, value):
    """One head. Deliberately uses QK-normalized-style raw dot products, no 1/sqrt(D)."""
    if query.shape != key.shape or key.shape != value.shape or query.ndim != 2:
        raise ValueError("this tiny equal-length head expects Q,K,V [T,D]")
    scores = query @ key.T
    allowed = torch.ones_like(scores, dtype=torch.bool).tril()
    probabilities = scores.masked_fill(~allowed, -torch.inf).softmax(-1)
    return probabilities @ value


@dataclass(frozen=True)
class CacheLayer:
    kv_heads: int
    head_width: int
    window: int | None = None
    tied: bool = False


def kv_budget(layers, *, batch, length, bytes_per_element, retain_local_only, compact_global, fraction=.25):
    """KV payload estimate only: no weights, scales, positions, allocator or workspaces.

    Pass one layer per *stored owner*, so cross-layer sharing must be accounted for
    explicitly by the caller. No automatic inference from attention masks.
    """
    for number in (batch, length, bytes_per_element):
        if type(number) is not int or number < 1:
            raise ValueError("batch, length and bytes_per_element must be positive integers")
    local_bytes = global_bytes = reconstruction_bytes = 0
    for layer in layers:
        if type(layer.kv_heads) is not int or layer.kv_heads < 1:
            raise ValueError("kv_heads must be positive")
        rotary = len(rotary_indices(layer.head_width, fraction))
        if layer.window is not None and (type(layer.window) is not int or layer.window < 1):
            raise ValueError("window must be positive or None")
        slots = min(length, layer.window) if retain_local_only and layer.window else length
        compressed = compact_global and layer.tied and layer.window is None
        coords = layer.head_width + rotary if compressed else 2 * layer.head_width
        amount = batch * slots * layer.kv_heads * coords * bytes_per_element
        if layer.window is None:
            global_bytes += amount
        else:
            local_bytes += amount
        if compressed:
            reconstruction_bytes = max(reconstruction_bytes,
                batch * slots * layer.kv_heads * layer.head_width * bytes_per_element)
    total = local_bytes + global_bytes
    return {"local_bytes": local_bytes, "global_bytes": global_bytes,
            "persistent_bytes": total, "persistent_gib": total / 2**30,
            "one_layer_full_key_payload_bytes": reconstruction_bytes,
            "scope": "payload estimate; reconstruction field is one complete key, not process peak"}


def parameter_counts():
    """Integer formulas at explicitly named module boundaries, no large allocations."""
    p, d, position_count = 48 * 48 * 3, 3840, 1120
    components = {"patch_ln1": 2 * p, "patch_weight": p * d, "patch_bias": d,
                  "patch_ln2": 2 * d, "positions": position_count * 2 * d,
                  "position_ln": 2 * d, "output_projection": d * d}
    return {"ple_e2": 262144 * 35 * 256, "ple_e4": 262144 * 42 * 256,
            "vision_components": components, "vision_total": sum(components.values()),
            "vision_before_output_projection": sum(components.values()) - d*d,
            "audio_projection": 640 * d,
            "sparse_ffn_only": {"all_matrix_parameters": 3 * 2816 * 704 * (128 + 3),
                                "selected_matrix_parameters_per_token": 3 * 2816 * 704 * (8 + 3),
                                "ratio": (8 + 3) / (128 + 3)},
            "scope": "FFN counts omit router, norms, attention, embeddings and modality modules"}
