"""Original CPU arithmetic for sequence state and one-head causal attention.

Only Python standard library. Hand-set parameters expose information flow;
there is no trained model, tokenizer, dropout, positional encoding or GPU.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
from pathlib import Path

Matrix = list[list[float]]


def shape(matrix: Matrix) -> tuple[int, int]:
    if not matrix or not matrix[0]:
        raise ValueError("Expected a nonempty matrix.")
    width = len(matrix[0])
    if any(len(row) != width for row in matrix):
        raise ValueError("Ragged matrix.")
    if any(not math.isfinite(x) for row in matrix for x in row):
        raise ValueError("Matrix entries must be finite.")
    return len(matrix), width


def matmul(left: Matrix, right: Matrix) -> Matrix:
    rows, inner = shape(left)
    inner_right, cols = shape(right)
    if inner != inner_right:
        raise ValueError("Matrix inner dimensions differ.")
    return [[sum(left[i][k] * right[k][j] for k in range(inner))
             for j in range(cols)] for i in range(rows)]


def transpose(matrix: Matrix) -> Matrix:
    shape(matrix)
    return [list(column) for column in zip(*matrix)]


def softmax(scores: list[float]) -> list[float]:
    """Accept finite scores or -inf for forbidden positions, not +inf/NaN."""
    if not scores or any(math.isnan(x) or x == math.inf for x in scores):
        raise ValueError("Invalid scores.")
    maximum = max(scores)
    if maximum == -math.inf:
        raise ValueError("Every position is masked; no distribution exists.")
    masses = [math.exp(x - maximum) for x in scores]
    denominator = sum(masses)
    return [mass / denominator for mass in masses]


def attend(q: Matrix, k: Matrix, v: Matrix, *, causal: bool = True) -> dict:
    """Square self-attention. True means query row i may read key j <= i."""
    length, key_width = shape(q)
    if shape(k) != (length, key_width) or shape(v)[0] != length:
        raise ValueError("Expected matching Q/K shapes and one V row per key.")
    raw = matmul(q, transpose(k))
    scaled = [[score / math.sqrt(key_width) for score in row] for row in raw]
    allowed = [[not causal or j <= i for j in range(length)] for i in range(length)]
    weights = [softmax([score if keep else -math.inf
                        for score, keep in zip(row, mask)])
               for row, mask in zip(scaled, allowed)]
    return {"q": q, "k": k, "v": v, "scaled_scores": scaled,
            "allowed": allowed, "weights": weights,
            "output": matmul(weights, v)}


def self_attention(x: Matrix, wq: Matrix, wk: Matrix, wv: Matrix,
                   *, causal: bool = True) -> dict:
    return attend(matmul(x, wq), matmul(x, wk), matmul(x, wv), causal=causal)


def bigram_distribution(prefix: list[str]) -> list[float]:
    """Authored three-symbol vocabulary [A, B, C], not a learned language model."""
    table = {"A": [0.1, 0.7, 0.2], "B": [0.6, 0.1, 0.3], "C": [0.2, 0.3, 0.5]}
    if not prefix or prefix[-1] not in table:
        raise ValueError("Expected a prefix ending in A, B or C.")
    return table[prefix[-1]][:]


def rnn_states(x: Matrix, wx: Matrix, wh: Matrix, bias: list[float],
               initial: list[float] | None = None) -> Matrix:
    """One layer: h_t=tanh(x_t @ Wx + h_previous @ Wh + b)."""
    _, input_width = shape(x)
    weight_input, hidden_width = shape(wx)
    if weight_input != input_width or shape(wh) != (hidden_width, hidden_width):
        raise ValueError("Invalid RNN weight shapes.")
    previous = [0.0] * hidden_width if initial is None else initial[:]
    if len(bias) != hidden_width or len(previous) != hidden_width:
        raise ValueError("Invalid bias or initial-state width.")
    shape([bias, previous])
    states = []
    for row in x:
        incoming = matmul([row], wx)[0]
        memory = matmul([previous], wh)[0]
        previous = [math.tanh(a + b + c) for a, b, c in zip(incoming, memory, bias)]
        states.append(previous)
    return states


def mix_future(x: Matrix) -> Matrix:
    """Deliberately WRONG for next-token prediction: add the next input row."""
    rows, width = shape(x)
    return [[x[i][j] + (x[i + 1][j] if i + 1 < rows else 0.0)
             for j in range(width)] for i in range(rows)]


def nll(logits: list[float], target: int) -> float:
    if not logits or not 0 <= target < len(logits) or not all(map(math.isfinite, logits)):
        raise ValueError("Invalid target or logits.")
    maximum = max(logits)
    return maximum + math.log(sum(math.exp(x - maximum) for x in logits)) - logits[target]


X = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
IDENTITY = [[1.0, 0.0], [0.0, 1.0]]
VALUE_PROJECTION = [[2.0, 0.0], [0.0, 4.0]]


def example(x: Matrix, *, causal: bool = True) -> dict:
    return self_attention(x, IDENTITY, IDENTITY, VALUE_PROJECTION, causal=causal)


def future_derivative(*, causal: bool, epsilon: float = 1e-5) -> float:
    """Central difference d output[0,0] / d input[2,0]."""
    plus, minus = [row[:] for row in X], [row[:] for row in X]
    plus[2][0] += epsilon
    minus[2][0] -= epsilon
    return (example(plus, causal=causal)["output"][0][0]
            - example(minus, causal=causal)["output"][0][0]) / (2 * epsilon)


def build_report() -> dict:
    changed = [row[:] for row in X]
    changed[2] = [10.0, -5.0]
    run = example(X)
    prefixes = [["A", "C"], ["B", "C"]]
    scalar_inputs = [[[1.0], [0.0]], [[-1.0], [0.0]]]
    states = [rnn_states(x, [[1.0]], [[0.5]], [0.0]) for x in scalar_inputs]
    # This fixed head converts the two different final states into two distributions.
    heads = [softmax([history[-1][0], -history[-1][0]]) for history in states]
    copy_logits = [[10.0 if i == target else 0.0 for i in range(3)] for target in [0, 1]]
    copy_losses = [nll(scores, target) for scores, target in zip(copy_logits, [0, 1])]
    next_losses = [nll(scores, target) for scores, target in zip(copy_logits, [1, 2])]
    unmasked = example(X, causal=False)
    wrong_scores = [score if keep else 0.0
                    for score, keep in zip(run["scaled_scores"][0], run["allowed"][0])]
    return {
        "reproduction": {
            "python": platform.python_version(), "library": "standard library only",
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "data": "Authored vectors and hand-set parameters; no training or language-quality claim",
        },
        "sequence": {"prefixes": prefixes,
                     "bigram_probabilities": [bigram_distribution(p) for p in prefixes],
                     "scalar_inputs": scalar_inputs, "rnn_states": states,
                     "rnn_head_probabilities": heads,
                     "linear_gradient_chain_20": {"factor_0.5": 0.5 ** 20, "factor_1.5": 1.5 ** 20}},
        "causal": run,
        "future_input_change": {
            "changed_x": changed, "causal_output": example(changed)["output"],
            "unmasked_original": unmasked["output"],
            "unmasked_changed": example(changed, causal=False)["output"],
            "bad_preprocessing_original": example(mix_future(X))["output"],
            "bad_preprocessing_changed": example(mix_future(changed))["output"],
            "finite_difference_causal": future_derivative(causal=True),
            "finite_difference_unmasked": future_derivative(causal=False)},
        "wrong_mask": {"scores_zeroed_then_softmax": softmax(wrong_scores),
                       "softmax_then_zeroed": [a if keep else 0.0 for a, keep
                                               in zip(unmasked["weights"][0], run["allowed"][0])]},
        "label_alignment": {"input_ids": [0, 1], "correct_next_ids": [1, 2],
                            "copy_logits": copy_logits,
                            "wrong_same_position_mean_nll": sum(copy_losses) / 2,
                            "correct_next_position_mean_nll": sum(next_losses) / 2},
        "permuted_prefix": example([X[1], X[0], X[2]])["output"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Directory for an actual calculation report")
    args = parser.parse_args()
    report = build_report()
    args.out.mkdir(parents=True, exist_ok=True)
    destination = args.out / "report.json"
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(destination), "causal_output": report["causal"]["output"],
                      "rnn_final_states": [s[-1] for s in report["sequence"]["rnn_states"]],
                      "label_alignment": report["label_alignment"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
