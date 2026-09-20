"""Small, explicit arithmetic behind the MiMo-V2-Flash report.

Python standard library only. No model, tokenizer, downloaded code or training.
The three-token distributions are invented teaching inputs.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Sequence


SOURCE = {
    "paper": "https://arxiv.org/abs/2601.02780v2",
    "config": "https://huggingface.co/XiaomiMiMo/MiMo-V2-Flash/blob/1afd314a2406c282e0956375c34a676501c78649/config.json",
    "config_sha256": "3f04b3a6c7edc7062e2501dd83a7726c73a1a0383494c7dd4a8a9ab6ca046d79",
}
# 0: global attention; 1: sliding-window attention. First layer is special.
LAYER_PATTERN = (0, 1, 1, 1, 1, 0) + (1, 1, 1, 1, 1, 0) * 7


def _finite(values: Sequence[float], name: str) -> None:
    if not values or not all(math.isfinite(v) for v in values):
        raise ValueError(f"{name} must be a nonempty sequence of finite numbers")


def _positive_int(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def softmax(logits: Sequence[float]) -> list[float]:
    _finite(logits, "logits")
    peak = max(logits)
    numerators = [math.exp(x - peak) for x in logits]
    denominator = math.fsum(numerators)
    return [x / denominator for x in numerators]


def causal_window_positions(position: int, length: int, window: int) -> list[int]:
    """Zero-based keys: include current position, exclude all future positions."""
    _positive_int(length, "length")
    _positive_int(window, "window")
    if isinstance(position, bool) or not isinstance(position, int) or not 0 <= position < length:
        raise ValueError("position must be an integer inside the sequence")
    return list(range(max(0, position - window + 1), position + 1))


def sink_attention(
    scores: Sequence[float], values: Sequence[Sequence[float]], sink: float,
) -> dict:
    """One already-masked head; scores include the QK/sqrt(d) scaling.

    The virtual sink has value zero. This is the report's softmax mechanism,
    not a full model attention layer (no projections, RoPE or output scaling).
    """
    _finite(scores, "scores")
    if not math.isfinite(sink) or len(scores) != len(values):
        raise ValueError("finite sink and one value per score are required")
    width = len(values[0])
    for row in values:
        _finite(row, "value row")
        if len(row) != width:
            raise ValueError("all value rows must have the same width")
    probabilities = softmax([*scores, sink])
    real = probabilities[:-1]
    return {
        "real_weights": real,
        "sink_weight": probabilities[-1],
        "real_mass": math.fsum(real),
        "output": [math.fsum(w * row[j] for w, row in zip(real, values)) for j in range(width)],
    }


def kv_budget(tokens: int, batch: int = 1, bytes_per_element: int = 2, mtp_heads: int = 0) -> dict:
    """Ideal live decoding KV payload, with local caches physically evicted.

    K width=192, V width=128. Excludes allocator/quantization metadata,
    weights, activations, temporary workspace and parallel replication.
    """
    for value, name in ((tokens, "tokens"), (batch, "batch"), (bytes_per_element, "bytes_per_element")):
        _positive_int(value, name)
    if isinstance(mtp_heads, bool) or not isinstance(mtp_heads, int) or not 0 <= mtp_heads <= 3:
        raise ValueError("mtp_heads must be an integer from 0 to 3")
    unit = batch * bytes_per_element * (192 + 128)
    swa = 39 * 8 * min(tokens, 128) * unit
    global_cache = 9 * 4 * tokens * unit
    mtp = mtp_heads * 8 * min(tokens, 128) * unit
    all_global = 48 * 4 * tokens * unit
    return {
        "tokens": tokens, "batch": batch, "bytes_per_element": bytes_per_element,
        "mtp_heads": mtp_heads, "swa_bytes": swa, "global_bytes": global_cache,
        "main_bytes": swa + global_cache, "mtp_bytes": mtp,
        "total_bytes": swa + global_cache + mtp,
        "main_gib": (swa + global_cache) / 2**30,
        "all_global_comparator_bytes": all_global,
        "all_global_comparator_gib": all_global / 2**30,
        "comparator_over_main": all_global / (swa + global_cache),
    }


def _distribution(values: Sequence[float], name: str) -> None:
    _finite(values, name)
    if any(x <= 0 for x in values) or not math.isclose(math.fsum(values), 1.0, abs_tol=1e-12, rel_tol=0):
        raise ValueError(f"{name} must be strictly positive and sum to one")


def reverse_kl(p: Sequence[float], q: Sequence[float]) -> float:
    _distribution(p, "student")
    _distribution(q, "teacher")
    if len(p) != len(q):
        raise ValueError("student and teacher must use the same vocabulary")
    return math.fsum(a * (math.log(a) - math.log(b)) for a, b in zip(p, q))


def sample_score_gradient(
    p: Sequence[float], q: Sequence[float], mu: Sequence[float], token: int,
    bounds: tuple[float, float] | None = None,
) -> list[float]:
    """Gradient wrt student logits for one sampled token's frozen surrogate.

    A=stopgrad(log q-log p), w=stopgrad(p/mu), loss=-w*A*log p.
    Out-of-range ratios are discarded, not clamped. No ORM term is included.
    """
    reverse_kl(p, q)  # validate the two distributions and their lengths
    _distribution(mu, "rollout")
    if len(mu) != len(p):
        raise ValueError("rollout must use the same vocabulary")
    if isinstance(token, bool) or not isinstance(token, int) or not 0 <= token < len(p):
        raise ValueError("token index is outside the vocabulary")
    ratio = p[token] / mu[token]
    if bounds is not None:
        low, high = bounds
        if not math.isfinite(low) or not math.isfinite(high) or not 0 < low <= high:
            raise ValueError("bounds must be finite, positive and ordered")
        if not low <= ratio <= high:
            return [0.0] * len(p)
    coefficient = ratio * (math.log(p[token]) - math.log(q[token]))
    return [coefficient * (int(j == token) - pj) for j, pj in enumerate(p)]


def expected_rollout_gradient(p, q, mu, bounds=None) -> list[float]:
    """Enumerate every token under mu, removing Monte Carlo sampling noise."""
    rows = [sample_score_gradient(p, q, mu, k, bounds) for k in range(len(p))]
    return [math.fsum(mu[k] * rows[k][j] for k in range(len(p))) for j in range(len(p))]


def direct_kl_gradient(p: Sequence[float], q: Sequence[float]) -> list[float]:
    divergence = reverse_kl(p, q)
    return [pj * (math.log(pj) - math.log(qj) - divergence) for pj, qj in zip(p, q)]


def report() -> dict:
    p = softmax([0.4, -0.2, 0.8])
    q, mu = [0.2, 0.5, 0.3], [0.6, 0.2, 0.2]
    bounds = (0.5, 2.0)  # teaching choice, not reported training hyperparameters
    return {
        "meaning": "Deterministic CPU arithmetic; invented scores/distributions, not model training or inference",
        "source": SOURCE,
        "sink_input": {"scores": [0.0, 0.0], "values": [[2.0, 0.0], [0.0, 2.0]]},
        "sink_sweep": [{"sink": s, **sink_attention([0, 0], [[2, 0], [0, 2]], s)} for s in (-2.0, 0.0, 2.0)],
        "causal_window_example": {"position": 4, "length": 7, "window": 3, "allowed_keys": causal_window_positions(4, 7, 3)},
        "layer_counts": {"global": LAYER_PATTERN.count(0), "swa": LAYER_PATTERN.count(1)},
        "kv": [kv_budget(s) for s in (64, 32768, 262144)],
        "kv_with_three_mtp": kv_budget(262144, mtp_heads=3),
        "kl": {
            "student_logits": [0.4, -0.2, 0.8], "student": p, "teacher": q, "rollout": mu,
            "reverse_kl_nats": reverse_kl(p, q),
            "sample_token_zero_gradient": sample_score_gradient(p, q, mu, 0),
            "direct_gradient": direct_kl_gradient(p, q),
            "importance_expected_gradient": expected_rollout_gradient(p, q, mu),
            "illustrative_discard_bounds": bounds,
            "ratios": [a / b for a, b in zip(p, mu)],
            "discard_expected_gradient": expected_rollout_gradient(p, q, mu, bounds),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new output directory; existing paths are not overwritten")
    args = parser.parse_args()
    result = report()
    args.out.mkdir(parents=True, exist_ok=False)
    output = args.out / "report.json"
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Wrote {output}")
    print("Equal-score sink=0: each real weight=1/3; real mass=2/3.")
    print("256K main KV at B=1, 2 bytes: 5.6488037109375 GiB (ideal payload).")
    print("KL expectations are exact three-token sums, not training measurements.")


if __name__ == "__main__":
    main()
