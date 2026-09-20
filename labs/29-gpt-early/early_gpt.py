"""Original, standard-library CPU experiments for GPT 2018 -> GPT-2 -> GPT-3.

No weights, APIs, network, TensorFlow, or invented model generations.
Default prints results. --output-dir creates a new directory and refuses reuse.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import platform

HERE = Path(__file__).resolve().parent


def positive_int(value: int, name: str) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def parameter_parts(vocabulary: int, context: int, width: int, layers: int, *, final_norm: bool) -> dict:
    for name, value in [("vocabulary", vocabulary), ("context", context), ("width", width), ("layers", layers)]:
        positive_int(value, name)
    if type(final_norm) is not bool:
        raise ValueError("final_norm must be boolean")
    d = width
    per_layer = {
        "qkv_weight": d * (3 * d), "qkv_bias": 3 * d,
        "attention_output_weight": d * d, "attention_output_bias": d,
        "ffn_up_weight": d * (4 * d), "ffn_up_bias": 4 * d,
        "ffn_down_weight": 4 * d * d, "ffn_down_bias": d,
        "two_norm_gains_and_biases": 4 * d,
    }
    components = {"token_embedding": vocabulary * d, "position_embedding": context * d,
                  "all_blocks": layers * sum(per_layer.values()), "final_norm": 2 * d if final_norm else 0}
    return {"vocabulary": vocabulary, "context": context, "width": width, "layers": layers,
            "tied_output_head": True, "per_layer": per_layer, "components": components,
            "total": sum(components.values())}


def cross_entropy(logits: list[float], target: int) -> float:
    if not logits or any(not math.isfinite(x) for x in logits):
        raise ValueError("logits must be nonempty and finite")
    if type(target) is not int or not 0 <= target < len(logits):
        raise ValueError("target must index one class")
    top = max(logits)
    return math.log(math.fsum(math.exp(x - top) for x in logits)) + (top - logits[target])


def objective_example() -> dict:
    # Constructed hidden states, not a GPT inference result.
    hidden = [[2., 0.], [1., 1.]]
    weight = [1., 0.]
    scores = [math.fsum(x * w for x, w in zip(h, weight)) for h in hidden]
    cls_loss = cross_entropy(scores, 0)
    probabilities = [math.exp(s - max(scores)) for s in scores]
    total = math.fsum(probabilities)
    probabilities = [p / total for p in probabilities]
    gradient = [math.fsum((p - int(j == 0)) * hidden[j][i] for j, p in enumerate(probabilities)) for i in range(2)]
    updated = [w - .1 * g for w, g in zip(weight, gradient)]
    new_scores = [math.fsum(x * w for x, w in zip(h, updated)) for h in hidden]
    lm_correct_probabilities = [.5, .25]
    lm_loss = -math.fsum(math.log(p) for p in lm_correct_probabilities) / 2
    return {"scope": "Constructed classifier-head arithmetic; no pretrained representation or full-model training",
            "hidden": hidden, "head_weight": weight, "scores": scores, "target": 0,
            "candidate_probabilities": probabilities, "classification_loss": cls_loss,
            "lm_correct_probabilities": lm_correct_probabilities, "lm_mean_nll": lm_loss,
            "lambda": .5, "combined_mean_loss": cls_loss + .5 * lm_loss,
            "head_gradient_from_classification_only": gradient, "learning_rate": .1,
            "updated_head_weight_from_classification_only": updated,
            "classification_loss_after_one_head_step": cross_entropy(new_scores, 0)}


def score_candidates() -> dict:
    candidates = [
        {"name": "A", "logp": [-.4, -.4], "background_logp": [-.5, -.5]},
        {"name": "B", "logp": [-.6, -.6, -.6], "background_logp": [-1.2, -1.2, -1.2]},
    ]
    for row in candidates:
        row["average_logp"] = math.fsum(row["logp"]) / len(row["logp"])
        row["log_ratio"] = math.fsum(row["logp"]) - math.fsum(row["background_logp"])
    return {"scope": "Constructed log probabilities, not GPT outputs", "candidates": candidates,
            "average_winner": max(candidates, key=lambda r: r["average_logp"])["name"],
            "ratio_winner": max(candidates, key=lambda r: r["log_ratio"])["name"]}


def attention_mask(query_length: int, key_length: int) -> list[list[int]]:
    positive_int(query_length, "query_length")
    positive_int(key_length, "key_length")
    if query_length > key_length:
        raise ValueError("queries must be the last positions in the key sequence")
    return [[int(j <= key_length - query_length + i) for j in range(key_length)] for i in range(query_length)]


def prompt_budget(prompt_tokens: int, reserve: int, context: int) -> dict:
    for name, value in [("prompt_tokens", prompt_tokens), ("reserve", reserve)]:
        if type(value) is not int or value < 0:
            raise ValueError(f"{name} must be a nonnegative integer")
    positive_int(context, "context")
    remaining = context - prompt_tokens - reserve
    return {"prompt_tokens": prompt_tokens, "reserved_new_tokens": reserve,
            "context": context, "remaining_tokens": remaining, "fits": remaining >= 0}


def build_report() -> dict:
    gpt1 = parameter_parts(40478, 512, 768, 12, final_norm=False)
    gpt2 = []
    for name, layers, width, heads in [("124M",12,768,12), ("355M",24,1024,16), ("774M",36,1280,20), ("1558M",48,1600,25)]:
        row = parameter_parts(50257, 1024, width, layers, final_norm=True)
        row.update({"release_name": name, "heads": heads,
                    "weights_GiB_if_2_bytes_each_only": row["total"] * 2 / 2**30,
                    "full_MHA_KV_GiB_B1_S1024_2_bytes": 2 * layers * 1024 * width * 2 / 2**30})
        gpt2.append(row)
    compute = []
    for name, millions in [("125M",125),("350M",356),("760M",760),("1.3B",1320),
                           ("2.7B",2650),("6.7B",6660),("13B",12850),("175B",174600)]:
        flops = 6 * millions * 10**6 * 300 * 10**9
        compute.append({"name": name, "rounded_parameters_from_D1_millions": millions,
                        "training_tokens": 300_000_000_000, "approximate_flops": str(flops),
                        "PF_days": flops / (10**15 * 86400)})
    fixture_path = HERE / "data/prompt-fixture.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    measured = []
    for case in fixture["cases"]:
        if case["K"] is not None:
            if len(case["ids"]) != case["tokens"]:
                raise ValueError("Fixture token count is inconsistent")
            measured.append({"K": case["K"], **prompt_budget(case["tokens"], 128, 1024)})
    source_hashes = {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                     for name in ["early_gpt.py", "data/prompt-fixture.json"]}
    return {"python": platform.python_version(), "scope": "Actual CPU arithmetic and saved tokenizer measurements; no GPT weights or benchmark results",
            "input_sha256": source_hashes, "gpt2018_pretrained": gpt1, "gpt2_releases": gpt2,
            "gpt3_6NT": compute, "objective": objective_example(), "candidate_scoring": score_candidates(),
            "cached_attention": {"q1_k4": attention_mask(1, 4), "q2_k4": attention_mask(2, 4)},
            "packed_documents": {"tokens": ["甲","乙","eot","丙","丁","eot"],
                "ordinary_causal": attention_mask(6, 6),
                "alternative_isolated": [[int(j <= i and i//3 == j//3) for j in range(6)] for i in range(6)]},
            "actual_GPT2_tokenizer_prompt_budget": measured}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    text = json.dumps(build_report(), ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output_dir is None:
        print(text, end="")
    else:
        args.output_dir.mkdir(parents=True, exist_ok=False)
        with (args.output_dir / "report.json").open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print(f"Saved {args.output_dir / 'report.json'}")


if __name__ == "__main__":
    main()
