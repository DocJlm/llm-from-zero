"""Small, original CPU checks of MLA algebra, MoE routing and MTP positions.

No model weights, network access, GPU, training, or benchmark simulation.
Arrays use row-vector notation. The reference is DeepSeek-V3 report v2,
equations 1-25, and its pinned reference inference implementation.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import platform

import numpy as np


@dataclass(frozen=True)
class Dimensions:
    model: int = 6
    heads: int = 2
    latent: int = 3
    content: int = 2
    rotary: int = 2
    value: int = 2

    def __post_init__(self):
        if any(type(v) is not int or v <= 0 for v in vars(self).values()):
            raise ValueError("All dimensions must be positive integers")
        if self.rotary % 2:
            raise ValueError("The rotary dimension must be even")


def rms_norm(x: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """Unit-gain RMSNorm. Apply before caching, not across projections."""
    return x / np.sqrt(np.mean(x * x, axis=-1, keepdims=True) + eps)


def rotate(x: np.ndarray, positions: np.ndarray) -> np.ndarray:
    """Ordinary RoPE on the last axis; x is (tokens, ..., even channels)."""
    if x.shape[-1] % 2 or len(positions) != len(x):
        raise ValueError("RoPE requires even channels and one position per token")
    frequencies = 1 / (10000 ** (np.arange(0, x.shape[-1], 2) / x.shape[-1]))
    angles = positions[:, None] * frequencies[None, :]
    angles = angles.reshape((len(x),) + (1,) * (x.ndim - 2) + (-1,))
    real, imag = x[..., ::2], x[..., 1::2]
    result = np.empty_like(x)
    result[..., ::2] = real * np.cos(angles) - imag * np.sin(angles)
    result[..., 1::2] = real * np.sin(angles) + imag * np.cos(angles)
    return result


def causal_softmax(scores: np.ndarray, query_start: int = 0) -> np.ndarray:
    """scores: (query positions, heads, all cached key positions)."""
    if type(query_start) is not int or query_start < 0:
        raise ValueError("query_start must be a nonnegative integer")
    queries, _, keys = scores.shape
    if queries < 1 or query_start + queries != keys:
        raise ValueError("The key cache must end at the end of this query block")
    visible = np.arange(keys)[None, :] <= (query_start + np.arange(queries))[:, None]
    masked = np.where(visible[:, None, :], scores, -np.inf)
    exponents = np.exp(masked - np.max(masked, axis=-1, keepdims=True))
    return exponents / np.sum(exponents, axis=-1, keepdims=True)


class TinyMLA:
    """A single attention calculation, with fixed random float64 weights.

    Uses unit-gain RMSNorm for KV, direct queries, ordinary RoPE, no bias.
    Omits query compression, learned norm gains, YaRN, FP8, output residuals,
    and complete Transformer blocks. It is not a pretrained small DeepSeek.
    """

    def __init__(self, dimensions: Dimensions = Dimensions(), seed: int = 20260919):
        self.d = dimensions
        rng = np.random.default_rng(seed)
        d = self.d

        def matrix(*shape):
            return rng.normal(0, 0.3, size=shape)

        self.down = matrix(d.model, d.latent)
        self.key_up = matrix(d.heads, d.latent, d.content)
        self.value_up = matrix(d.heads, d.latent, d.value)
        self.query_content = matrix(d.model, d.heads * d.content)
        self.query_rotary = matrix(d.model, d.heads * d.rotary)
        self.key_rotary = matrix(d.model, d.rotary)
        self.output = matrix(d.heads * d.value, d.model)

    def project(self, x: np.ndarray, start: int = 0):
        d = self.d
        x = np.asarray(x, dtype=np.float64)
        if x.ndim != 2 or x.shape[1] != d.model or not len(x) or not np.isfinite(x).all():
            raise ValueError("Expected finite (positive token count, model width) input")
        positions = start + np.arange(len(x))
        latent = rms_norm(x @ self.down)
        qc = (x @ self.query_content).reshape(len(x), d.heads, d.content)
        qr = rotate((x @ self.query_rotary).reshape(len(x), d.heads, d.rotary), positions)
        kr = rotate(x @ self.key_rotary, positions)
        return qc, qr, latent, kr

    def expanded(self, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Expand each head's content K and V, then apply causal attention."""
        qc, qr, latent, kr = self.project(x)
        keys = np.einsum("tc,hck->thk", latent, self.key_up)
        values = np.einsum("tc,hcv->thv", latent, self.value_up)
        scores = np.einsum("shk,thk->sht", qc, keys)
        scores += np.einsum("shr,tr->sht", qr, kr)
        probabilities = causal_softmax(scores / np.sqrt(self.d.content + self.d.rotary))
        result = np.einsum("sht,thv->shv", probabilities, values)
        return result.reshape(len(x), -1) @ self.output, probabilities

    def absorbed(self, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Store latent and rotary key only, and reorder the two projections."""
        qc, qr, latent, kr = self.project(x)
        return self.from_cache(qc, qr, latent, kr, start=0)

    def from_cache(self, qc, qr, latent_cache, rotary_cache, start):
        query_in_latent = np.einsum("shk,hck->shc", qc, self.key_up)
        scores = np.einsum("shc,tc->sht", query_in_latent, latent_cache)
        scores += np.einsum("shr,tr->sht", qr, rotary_cache)
        probabilities = causal_softmax(scores / np.sqrt(self.d.content + self.d.rotary), start)
        mixed_latent = np.einsum("sht,tc->shc", probabilities, latent_cache)
        result = np.einsum("shc,hcv->shv", mixed_latent, self.value_up)
        return result.reshape(len(qc), -1) @ self.output, probabilities

    def cached_blocks(self, x: np.ndarray, block_lengths: list[int]) -> np.ndarray:
        """Demonstrate prompt chunks followed by decode using absolute masks.

        Concatenation is deliberately simple and is not a serving optimization.
        """
        if not block_lengths or any(type(n) is not int or n <= 0 for n in block_lengths):
            raise ValueError("Block lengths must be positive integers")
        if sum(block_lengths) != len(x):
            raise ValueError("Block lengths must cover all input positions exactly")
        latent_cache = np.empty((0, self.d.latent), dtype=np.float64)
        rotary_cache = np.empty((0, self.d.rotary), dtype=np.float64)
        outputs, start = [], 0
        for count in block_lengths:
            qc, qr, latent, kr = self.project(x[start:start + count], start)
            latent_cache = np.concatenate([latent_cache, latent])
            rotary_cache = np.concatenate([rotary_cache, kr])
            result, _ = self.from_cache(qc, qr, latent_cache, rotary_cache, start)
            outputs.append(result)
            start += count
        return np.concatenate(outputs)


def route(affinities, bias, top_k=2, route_scale=1.0, groups=1, keep_groups=1):
    """Select with s+b, weight with original s. Input s is already sigmoid(s).

    Stable sorting breaks ties by the smaller expert/group ID for this lab.
    This tie policy is not a promise about GPU topk. Group scoring uses the
    top two corrected scores, matching the V3 branch of the cited code.
    """
    scores = np.asarray(affinities, dtype=np.float64)
    bias = np.asarray(bias, dtype=np.float64)
    if scores.ndim != 2 or not len(scores) or scores.shape[1] < 1:
        raise ValueError("Expected a nonempty token-by-expert matrix")
    tokens, experts = scores.shape
    if not np.isfinite(scores).all() or np.any(scores <= 0) or np.any(scores >= 1):
        raise ValueError("Affinities must be finite and strictly between zero and one")
    if bias.shape != (experts,) or not np.isfinite(bias).all():
        raise ValueError("Expected one finite correction bias per expert")
    if any(type(n) is not int for n in (groups, keep_groups, top_k)):
        raise ValueError("Routing counts must be integers")
    if groups < 1 or experts % groups or not 1 <= keep_groups <= groups:
        raise ValueError("Invalid expert group configuration")
    group_width = experts // groups
    if not 1 <= top_k <= group_width * keep_groups:
        raise ValueError("Not enough available experts for top_k")
    if not np.isfinite(route_scale) or route_scale <= 0:
        raise ValueError("route_scale must be positive and finite")
    selection_scores = scores + bias
    if groups > 1:
        if group_width < 2:
            raise ValueError("This V3-style group rule needs at least two experts per group")
        grouped = selection_scores.reshape(tokens, groups, group_width)
        group_scores = np.sort(grouped, axis=-1)[..., -2:].sum(axis=-1)
        group_ids = np.argsort(-group_scores, axis=-1, kind="stable")[:, :keep_groups]
        allowed = np.zeros((tokens, groups), dtype=bool)
        np.put_along_axis(allowed, group_ids, True, axis=1)
        selection_scores = np.where(allowed[:, :, None], grouped, -np.inf).reshape(tokens, experts)
    indices = np.argsort(-selection_scores, axis=-1, kind="stable")[:, :top_k]
    selected_original = np.take_along_axis(scores, indices, axis=1)
    weights = route_scale * selected_original / selected_original.sum(axis=1, keepdims=True)
    return indices, weights


def load_counts(indices: np.ndarray, experts: int) -> np.ndarray:
    return np.bincount(np.asarray(indices).ravel(), minlength=experts)


def bias_feedback(bias, counts, gamma=0.1):
    """Illustrative sign update using this batch's average selection count.

    Not an implementation of the complete unpublished training controller.
    """
    bias, counts = np.asarray(bias, dtype=np.float64), np.asarray(counts, dtype=np.float64)
    if bias.ndim != 1 or counts.shape != bias.shape or not len(bias):
        raise ValueError("Bias and counts must have the same nonempty vector shape")
    if not np.isfinite(bias).all() or not np.isfinite(counts).all() or np.any(counts < 0):
        raise ValueError("Bias/counts must be finite and counts nonnegative")
    if not np.isfinite(gamma) or gamma < 0:
        raise ValueError("gamma must be finite and nonnegative")
    return bias - gamma * np.sign(counts - counts.mean())


def mtp_positions(tokens: list[int], depth: int) -> dict:
    """Position bookkeeping only, for equation 24's T denominator.

    tokens contains T+1 tokens. Main input has length T and labels shift one.
    At depth k, valid states have length T-k. No future answer is available
    to the main model during actual generation.
    """
    total = len(tokens) - 1
    if type(depth) is not int or not 1 <= depth < total:
        raise ValueError("MTP depth must be between one and T-1")
    return {
        "main_inputs": tokens[:-1], "main_targets": tokens[1:],
        "state_positions_zero_based": list(range(total - depth)),
        "teacher_tokens": tokens[depth:-1], "mtp_targets": tokens[depth + 1:],
        "valid_count": total - depth, "report_equation_denominator": total,
    }


def cache_budget(batch: int, layers: int, length: int, latent: int, rotary: int, bytes_per_number: int):
    values = (batch, layers, length, latent, rotary, bytes_per_number)
    if any(type(n) is not int or n <= 0 for n in values):
        raise ValueError("Budget inputs must be positive integers")
    elements = batch * layers * length * (latent + rotary)
    nbytes = elements * bytes_per_number
    return {"batch": batch, "layers": layers, "length": length, "latent": latent,
            "rotary": rotary, "bytes_per_number": bytes_per_number,
            "elements": elements, "bytes": nbytes, "GiB": nbytes / 2**30,
            "scope": "KV latent and rotary cache only; conditional estimate, not peak measurement"}


def make_report():
    rng = np.random.default_rng(42)
    inputs = rng.normal(size=(7, 6))
    mla = TinyMLA()
    expanded, probabilities = mla.expanded(inputs)
    absorbed, _ = mla.absorbed(inputs)
    chunks = mla.cached_blocks(inputs, [3, 2, 1, 1])
    scores = np.array([[.8, .65, .55, .15], [.75, .7, .52, .2]])
    bias = np.array([-.3, -.1, .3, .1])
    uncorrected, _ = route(scores, np.zeros(4), route_scale=2.5)
    corrected, weights = route(scores, bias, route_scale=2.5)
    original_load = load_counts(uncorrected, 4)
    positions = mtp_positions([101, 102, 103, 104, 105, 106, 107], 1)
    return {
        "experiment": "original CPU mechanism checks; no training, model weights or performance benchmark",
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "dtype": "float64"},
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "mla": {"dimensions": vars(mla.d), "weight_seed": 20260919, "input_seed": 42,
                "inputs": inputs.tolist(), "expanded_output": expanded.tolist(),
                "absorbed_output": absorbed.tolist(), "chunked_output": chunks.tolist(),
                "attention_probabilities": probabilities.tolist(), "chunk_lengths": [3, 2, 1, 1],
                "max_abs_expanded_absorbed": float(np.max(np.abs(expanded-absorbed))),
                "max_abs_full_chunked": float(np.max(np.abs(absorbed-chunks)))},
        "routing": {"affinities": scores.tolist(), "bias": bias.tolist(), "route_scale": 2.5,
                    "indices_before": uncorrected.tolist(), "indices_after": corrected.tolist(),
                    "weights_after": weights.tolist(), "load_before": original_load.tolist(),
                    "one_feedback_update_from_zero": bias_feedback(np.zeros(4), original_load).tolist()},
        "mtp_positions": positions,
        "v3_cache_estimate": cache_budget(1, 61, 131072, 512, 64, 2),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="Create a new directory; refuse to overwrite results")
    args = parser.parse_args()
    result = make_report()
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=False)
        (args.output_dir / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"mla_max_abs_difference": result['mla']['max_abs_expanded_absorbed'],
                      "cached_blocks_max_abs_difference": result['mla']['max_abs_full_chunked'],
                      "routing": result['routing'], "mtp_positions": result['mtp_positions'],
                      "conditional_cache_GiB": result['v3_cache_estimate']['GiB']}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
