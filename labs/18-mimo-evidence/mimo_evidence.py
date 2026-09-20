"""Original CPU arithmetic for reading MiMo evidence; no model or training run."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
from fractions import Fraction
from pathlib import Path
from statistics import pstdev
from typing import Sequence


def integer(value: int, name: str, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def pass_at_k(n: int, correct: int, k: int) -> Fraction:
    """Fraction of k-subsets of these n candidates containing a correct one.

    This is the usual finite-sample pass@k estimator when candidates are sampled
    under the same policy and sampling protocol. It does not select an answer.
    """
    integer(n, "n", 1)
    integer(correct, "correct")
    integer(k, "k", 1)
    if correct > n or k > n:
        raise ValueError("require correct <= n and k <= n")
    return 1 - Fraction(math.comb(n - correct, k), math.comb(n, k))


def grouped_reward(
    passed: Sequence[Sequence[bool]], weights: Sequence[Fraction], *, strict: bool
) -> Fraction:
    """Constructed difficulty groups, ordered easiest to hardest.

    Weights are teaching choices; the MiMo report does not specify these values.
    Strict requires all tests in this and every lower group; soft divides each
    group's weight equally among its tests. Test execution is outside this lab.
    """
    if not passed or len(passed) != len(weights):
        raise ValueError("one nonempty test group per weight is required")
    if any(not group or any(type(v) is not bool for v in group) for group in passed):
        raise ValueError("each group must contain bool outcomes")
    if any(not isinstance(w, Fraction) or w <= 0 for w in weights) or sum(weights) != 1:
        raise ValueError("positive Fraction weights must sum to one")
    total = Fraction(0)
    lower_groups_passed = True
    for group, weight in zip(passed, weights):
        lower_groups_passed = lower_groups_passed and all(group)
        if strict:
            if lower_groups_passed:
                total += weight
        else:
            total += weight * Fraction(sum(group), len(group))
    return total


def relative_advantages(rewards: Sequence[float]) -> dict:
    """Population standard deviation; constant-reward groups are filtered here.

    This explicit toy convention is not a reconstruction of MiMo's RL code.
    There is no token loss, policy ratio, optimizer, or policy update.
    """
    if len(rewards) < 2 or any(not math.isfinite(float(r)) for r in rewards):
        raise ValueError("need at least two finite rewards")
    mean = math.fsum(rewards) / len(rewards)
    std = pstdev(rewards)
    return {"mean": mean, "population_std": std, "filtered": std == 0,
            "advantages": [0.0] * len(rewards) if std == 0 else [(r - mean) / std for r in rewards]}


def parallel_mtp_positions(tokens: Sequence[int], depth: int) -> list[dict]:
    """Index illustration for report Figure 2, not a neural MTP implementation.

    At offset depth, read the main hidden state at s and teacher token s+depth;
    predict s+depth+1. Each branch reads the main hidden state, not the previous
    MTP branch. Actual speculative inference uses proposed, not teacher, tokens.
    """
    integer(depth, "depth", 1)
    if len(tokens) < depth + 2:
        raise ValueError("need a main input, a shifted teacher token, and a target")
    return [{"main_position": s, "main_input_token": tokens[s],
             "teacher_position": s + depth, "teacher_token": tokens[s + depth],
             "target_position": s + depth + 1, "target_token": tokens[s + depth + 1]}
            for s in range(len(tokens) - depth - 1)]


def parameter_counts(config: dict) -> dict:
    """Count the fixed published MiMo-7B layout, including Q/K/V biases.

    MiMo uses the Qwen2 attention/MLP layout plus its small MTP wrapper.
    Different architectures must not silently reuse this function.
    """
    names = ("layers", "hidden", "intermediate", "query_heads", "kv_heads", "head_dim", "vocab", "mtp_layers")
    for name in names:
        integer(config[name], name, 1)
    if config["tie_embeddings"] is not False or config["qkv_bias"] is not True:
        raise ValueError("this derivation requires untied embeddings and Q/K/V biases")
    h, f, d = config["hidden"], config["intermediate"], config["head_dim"]
    q, kv = config["query_heads"] * d, config["kv_heads"] * d
    if q != h or config["query_heads"] % config["kv_heads"]:
        raise ValueError("this layout requires q=h and integral grouped query heads")
    attention = h * q + 2 * h * kv + q * h + q + 2 * kv
    ffn = 3 * h * f
    layer = attention + ffn + 2 * h
    embeddings_and_head = 2 * config["vocab"] * h
    main = config["layers"] * layer + embeddings_and_head + h
    # The MTP wrapper has 5 RMSNorm weights and a (2h -> h) projection.
    mtp_each = attention + ffn + 5 * h + 2 * h * h
    return {"attention_per_layer": attention, "ffn_per_layer": ffn,
            "decoder_layer": layer, "embeddings_and_head": embeddings_and_head,
            "main": main, "mtp_each": mtp_each,
            "with_mtp": main + config["mtp_layers"] * mtp_each}


def kv_cache_bytes(*, layers: int, kv_heads: int, head_dim: int,
                   tokens: int, batch: int = 1, element_bytes: int = 2) -> int:
    """Dense uncompressed K+V only; excludes MTP cache, allocator and activations."""
    for name, value in locals().copy().items():
        integer(value, name, 1)
    return 2 * layers * kv_heads * head_dim * tokens * batch * element_bytes


def fraction_value(value: Fraction) -> dict:
    return {"exact": str(value), "decimal": float(value)}


def build_report(config: dict) -> dict:
    # Four imaginary questions with four candidate correctness labels apiece.
    candidates = [[True, False, False, False], [True, True, False, False],
                  [False, False, False, False], [True, True, True, True]]
    per_question = []
    for answers in candidates:
        per_question.append({"correctness": answers, "correct": sum(answers),
                             "metrics": {f"pass@{k}": fraction_value(pass_at_k(len(answers), sum(answers), k))
                                         for k in (1, 2, 4)}})
    averages = {f"pass@{k}": fraction_value(sum((pass_at_k(4, sum(a), k) for a in candidates), Fraction(0)) / 4)
                for k in (1, 2, 4)}
    weights = [Fraction(1, 5), Fraction(3, 10), Fraction(1, 2)]
    outcomes = {"A": [[True, True], [True, False], [False, False]],
                "B": [[True, False], [True, True], [True, True]],
                "all_pass": [[True, True]] * 3, "none_pass": [[False, False]] * 3}
    rewards = {name: {"passed": groups,
                      "strict": fraction_value(grouped_reward(groups, weights, strict=True)),
                      "soft": fraction_value(grouped_reward(groups, weights, strict=False))}
               for name, groups in outcomes.items()}
    counts = parameter_counts(config)
    stored_bytes = counts["with_mtp"] * config["weight_bytes_assumed"]
    if stored_bytes != config["index_total_size"]:
        raise ValueError("parameter derivation disagrees with the pinned weight index")
    cache_rows = []
    for length in (1024, 8192, 32768, 49152):
        size = kv_cache_bytes(layers=config["layers"], kv_heads=config["kv_heads"],
                              head_dim=config["head_dim"], tokens=length)
        cache_rows.append({"tokens": length, "batch": 1, "kv_element_bytes": 2,
                           "main_kv_bytes": size, "main_kv_gib": size / 2**30,
                           "weight_plus_main_kv_gib_lower_bound": (stored_bytes + size) / 2**30})
    return {
        "kind": "constructed_cpu_arithmetic_not_mimo_training_or_benchmark",
        "environment": {"python": platform.python_version(), "dependencies": "standard library only"},
        "sources": {"report": "https://arxiv.org/abs/2505.07608v2", "architecture": config},
        "evaluation": {"per_question": per_question, "macro_average": averages,
                       "interpretation": "pass@1 is mean correctness; pass@k needs an oracle/verifier to detect a correct candidate"},
        "rewards": {"group_weights": [str(w) for w in weights], "examples": rewards,
                    "soft_advantages": relative_advantages([float(grouped_reward(g, weights, strict=False)) for g in outcomes.values()]),
                    "all_equal": relative_advantages([1.0] * 4)},
        "parallel_mtp_index_only": {str(d): parallel_mtp_positions(list(range(101, 108)), d) for d in (1, 2, 3)},
        "resource_estimates": {"parameters": counts, "assumed_weight_bytes": stored_bytes,
                               "weight_gib": stored_bytes / 2**30,
                               "main_kv": cache_rows,
                               "excluded": ["activations", "temporary buffers", "allocator overhead", "MTP KV", "training states"],
                               "not_a_device_fit_guarantee": True},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    config_path = Path(__file__).with_name("architecture.json")
    report = build_report(json.loads(config_path.read_text(encoding="utf-8")))
    report["source_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report["architecture_sha256"] = hashlib.sha256(config_path.read_bytes()).hexdigest()
    # A new directory makes accidental overwrites explicit.
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.out), "average_metrics": report["evaluation"]["macro_average"],
                      "parameters": report["resource_estimates"]["parameters"],
                      "kind": report["kind"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
