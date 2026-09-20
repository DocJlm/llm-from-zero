"""Original standard-library CPU calculations for heads and position information.

All parameters are hand-set. No training, weights, tokenizer or paid service.
Row vectors multiply input-by-output weight matrices throughout.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
from pathlib import Path

Matrix = list[list[float]]


def shape(x: Matrix) -> tuple[int, int]:
    if not x or not x[0] or any(len(row) != len(x[0]) for row in x):
        raise ValueError("Expected a nonempty rectangular matrix.")
    if any(not math.isfinite(v) for row in x for v in row):
        raise ValueError("Expected finite entries.")
    return len(x), len(x[0])


def transpose(x: Matrix) -> Matrix:
    shape(x)
    return [list(row) for row in zip(*x)]


def matmul(a: Matrix, b: Matrix) -> Matrix:
    rows, inner = shape(a)
    other, cols = shape(b)
    if inner != other:
        raise ValueError("Incompatible matrix shapes.")
    return [[sum(a[i][k] * b[k][j] for k in range(inner))
             for j in range(cols)] for i in range(rows)]


def concat_columns(blocks: list[Matrix]) -> Matrix:
    if not blocks or any(shape(block)[0] != shape(blocks[0])[0] for block in blocks):
        raise ValueError("Column blocks need the same row count.")
    return [[value for block in blocks for value in block[i]] for i in range(len(blocks[0]))]


def split_heads(x: Matrix, heads: int) -> list[Matrix]:
    _, width = shape(x)
    if not isinstance(heads, int) or heads < 1 or width % heads:
        raise ValueError("Width must be divisible by a positive head count.")
    head_width = width // heads
    return [[row[h * head_width:(h + 1) * head_width] for row in x] for h in range(heads)]


def merge_heads(blocks: list[Matrix]) -> Matrix:
    if not blocks or any(shape(b) != shape(blocks[0]) for b in blocks):
        raise ValueError("All heads must share sequence and feature dimensions.")
    return concat_columns(blocks)


def softmax(scores: list[float]) -> list[float]:
    if not scores or any(math.isnan(x) or x == math.inf for x in scores):
        raise ValueError("Invalid score.")
    maximum = max(scores)
    if maximum == -math.inf:
        raise ValueError("No visible key.")
    masses = [math.exp(x - maximum) for x in scores]
    return [mass / sum(masses) for mass in masses]


def attention(q: Matrix, k: Matrix, v: Matrix, *, causal: bool = True,
              bias: Matrix | None = None) -> dict:
    length, width = shape(q)
    if shape(k) != (length, width) or shape(v)[0] != length:
        raise ValueError("This lab uses square self-attention.")
    if bias is not None and shape(bias) != (length, length):
        raise ValueError("Bias needs one entry per query/key pair.")
    scores = matmul(q, transpose(k))
    scaled = [[score / math.sqrt(width) + (bias[i][j] if bias is not None else 0.0)
               for j, score in enumerate(row)] for i, row in enumerate(scores)]
    weights = [softmax([s if not causal or j <= i else -math.inf for j, s in enumerate(row)])
               for i, row in enumerate(scaled)]
    return {"q": q, "k": k, "v": v, "scores": scaled,
            "weights": weights, "output": matmul(weights, v)}


def validate_projection_shapes(x: Matrix, wq: Matrix, wk: Matrix, wv: Matrix, wo: Matrix):
    _, width = shape(x)
    if any(shape(w) != (width, width) for w in [wq, wk, wv, wo]):
        raise ValueError("This MHA example uses four width-by-width projections.")


def from_projected(q: Matrix, k: Matrix, v: Matrix, wo: Matrix, heads: int, *, causal: bool) -> dict:
    qh, kh, vh = split_heads(q, heads), split_heads(k, heads), split_heads(v, heads)
    details = [attention(a, b, c, causal=causal) for a, b, c in zip(qh, kh, vh)]
    joined = merge_heads([head["output"] for head in details])
    return {"heads": details, "concatenated": joined, "output": matmul(joined, wo)}


def multi_head_fused(x: Matrix, wq: Matrix, wk: Matrix, wv: Matrix, wo: Matrix,
                     heads: int, *, causal: bool = True) -> dict:
    validate_projection_shapes(x, wq, wk, wv, wo)
    width = len(x[0])
    fused = matmul(x, concat_columns([wq, wk, wv]))
    q, k, v = [[row[part * width:(part + 1) * width] for row in fused] for part in range(3)]
    return from_projected(q, k, v, wo, heads, causal=causal)


def multi_head_explicit(x: Matrix, wq: Matrix, wk: Matrix, wv: Matrix, wo: Matrix,
                        heads: int, *, causal: bool = True) -> dict:
    validate_projection_shapes(x, wq, wk, wv, wo)
    q_blocks, k_blocks, v_blocks = [split_heads(w, heads) for w in [wq, wk, wv]]
    details = [attention(matmul(x, q), matmul(x, k), matmul(x, v), causal=causal)
               for q, k, v in zip(q_blocks, k_blocks, v_blocks)]
    joined = merge_heads([head["output"] for head in details])
    return {"heads": details, "concatenated": joined, "output": matmul(joined, wo)}


def add_positions(x: Matrix, positions: Matrix) -> Matrix:
    if shape(x) != shape(positions):
        raise ValueError("Content and position matrices must have the same shape.")
    return [[a + b for a, b in zip(row, pos)] for row, pos in zip(x, positions)]


def learned_positions(table: Matrix, indices: list[int]) -> Matrix:
    length, _ = shape(table)
    if not indices or any(not isinstance(i, int) or not 0 <= i < length for i in indices):
        raise ValueError("Position index outside the learned table.")
    return [table[i][:] for i in indices]


def sinusoidal(indices: list[int], width: int, base: float = 10000.0) -> Matrix:
    if not isinstance(width, int) or width < 2 or width % 2:
        raise ValueError("This paired implementation requires positive even width.")
    if not math.isfinite(base) or base <= 1:
        raise ValueError("Base must be finite and above one.")
    if not indices or any(not isinstance(i, int) or i < 0 for i in indices):
        raise ValueError("Position indices must be nonnegative integers.")
    result = []
    for pos in indices:
        row = []
        for pair in range(width // 2):
            angle = pos / (base ** (2 * pair / width))
            row.extend([math.sin(angle), math.cos(angle)])
        result.append(row)
    return result


def shift_sinusoidal(row: list[float], offset: int, base: float = 10000.0) -> list[float]:
    """Angle addition on each [sin,cos] pair; not a RoPE implementation."""
    if len(row) < 2 or len(row) % 2 or not math.isfinite(base) or base <= 1:
        raise ValueError("Need pairs and a finite base above one.")
    shape([row])
    result = []
    for pair in range(len(row) // 2):
        angle = offset / (base ** (2 * pair / len(row)))
        sine, cosine = row[2 * pair:2 * pair + 2]
        result.extend([sine * math.cos(angle) + cosine * math.sin(angle),
                       cosine * math.cos(angle) - sine * math.sin(angle)])
    return result


def relative_bias(indices: list[int], slope: float) -> Matrix:
    """Authored symmetric distance penalty; causal masking is a separate step."""
    if not indices or not math.isfinite(slope) or slope < 0 or any(not isinstance(i, int) for i in indices):
        raise ValueError("Need integer positions and a finite nonnegative slope.")
    return [[-slope * abs(i - j) for j in indices] for i in indices]


def permute(x: Matrix, order: list[int]) -> Matrix:
    rows, _ = shape(x)
    if sorted(order) != list(range(rows)):
        raise ValueError("Not a permutation of the row indices.")
    return [x[i][:] for i in order]


def max_difference(a: Matrix, b: Matrix) -> float:
    if shape(a) != shape(b):
        raise ValueError("Cannot compare different shapes.")
    return max(abs(x - y) for ra, rb in zip(a, b) for x, y in zip(ra, rb))


X = [[1.0, 0.0, 2.0, 0.0], [0.0, 1.0, 0.0, 2.0], [1.0, 0.0, 0.0, 1.0]]
I4 = [[float(i == j) for j in range(4)] for i in range(4)]
WO = [[1., 0., 1., 0.], [0., 1., 0., 1.], [1., 0., -1., 0.], [0., 1., 0., -1.]]
POSITION_TABLE = [[0., 0., 0., 0.], [1., 0., 0., 0.], [0., 1., 0., 0.]]


def example(x: Matrix, *, causal: bool = True) -> dict:
    return multi_head_fused(x, I4, I4, I4, WO, 2, causal=causal)


def build_report() -> dict:
    order = [1, 0, 2]
    shuffled = permute(X, order)
    original = example(X)
    unmasked = example(X, causal=False)["output"]
    positional = learned_positions(POSITION_TABLE, [0, 1, 2])
    sine = sinusoidal([0, 1, 2], 4)
    shifted_sine = sinusoidal([10, 11, 12], 4)
    qk_zero = [[0., 0.]] * 3
    values = [[10.], [20.], [30.]]
    rel = attention(qk_zero, qk_zero, values, bias=relative_bias([0, 1, 2], math.log(2)))
    rel_shift = attention(qk_zero, qk_zero, values, bias=relative_bias([10, 11, 12], math.log(2)))
    def dot(a, b):
        return sum(x * y for x, y in zip(a, b))
    return {
        "reproduction": {"python": platform.python_version(), "dependencies": "standard library",
                         "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                         "data": "Authored vectors and hand-set weights; no training or capability evaluation"},
        "multihead": {"x": X, "wq_wk_wv": I4, "wo": WO, "result": original,
                      "fused_vs_explicit_max_difference": max_difference(original["output"], multi_head_explicit(X, I4, I4, I4, WO, 2)["output"]),
                      "projection_parameters_without_bias": sum(len(row) for w in [I4, I4, I4, WO] for row in w),
                      "score_entries": 2 * len(X) ** 2},
        "permutation": {
            "order": order,
            "unmasked_equivariance_max_difference": max_difference(example(shuffled, causal=False)["output"], permute(unmasked, order)),
            "causal_last_original": original["output"][-1],
            "causal_last_permuted": example(shuffled)["output"][-1],
            "causal_all_rows_equivariance_difference": max_difference(example(shuffled)["output"], permute(original["output"], order)),
            "learned_form_original_last": example(add_positions(X, positional))["output"][-1],
            "learned_form_fixed_slots_permuted_last": example(add_positions(shuffled, positional))["output"][-1],
            "content_and_positions_together_last": example(permute(add_positions(X, positional), order))["output"][-1],
            "sinusoidal_original_last": example(add_positions(X, sine))["output"][-1],
            "sinusoidal_fixed_slots_permuted_last": example(add_positions(shuffled, sine))["output"][-1]},
        "positions": {"hand_set_learned_form_table": positional, "sinusoidal_width4": sine,
                      "shift_identity_error": max_difference([shift_sinusoidal(sine[1], 7)], sinusoidal([8], 4)),
                      "pure_position_dot_0_1": dot(sine[0], sine[1]),
                      "pure_position_dot_10_11": dot(shifted_sine[0], shifted_sine[1]),
                      "content_plus_position_dot_0_1": dot(add_positions(X, sine)[0], add_positions(X, sine)[1]),
                      "content_plus_position_dot_10_11": dot(add_positions(X, shifted_sine)[0], add_positions(X, shifted_sine)[1]),
                      "relative_bias_last_weights": rel["weights"][-1],
                      "relative_bias_last_output": rel["output"][-1],
                      "relative_common_shift_difference": max_difference(rel["output"], rel_shift["output"])},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = build_report()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
