"""Original, CPU-only arithmetic probes for GPT-3 v4 research.

This script never loads a model, calls an API, or produces GPT-3 benchmark scores.
Facts transcribed from tables are labelled separately from constructed examples.
Default: print JSON. --output: create one new file, never overwrite it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import random
from pathlib import Path


PAPER = "https://arxiv.org/pdf/2005.14165v4"
PDF_SHA = "97fd272f1fdfc18677462d0292f5fbf26ca86b4d1b485c2dba03269b643a0e83"
TOKENS = 300_000_000_000
PF_DAY = 10**15 * 86_400


def architecture_and_compute() -> list[dict]:
    # Table 2.1; its d=5140 and the 1.3B head-width mismatch are not corrected.
    # Table D.1 supplies a more precise, still rounded parameter count in millions.
    rows = [
        ("125M", 12, 768, 12, 64, 500_000, 6e-4, 125, 2.25e20, 2.60),
        ("350M", 24, 1024, 16, 64, 500_000, 3e-4, 356, 6.41e20, 7.42),
        ("760M", 24, 1536, 16, 96, 500_000, 2.5e-4, 760, 1.37e21, 15.8),
        ("1.3B", 24, 2048, 24, 128, 1_000_000, 2e-4, 1320, 2.38e21, 27.5),
        ("2.7B", 32, 2560, 32, 80, 1_000_000, 1.6e-4, 2650, 4.77e21, 55.2),
        ("6.7B", 32, 4096, 32, 128, 2_000_000, 1.2e-4, 6660, 1.20e22, 139),
        ("13B", 40, 5140, 40, 128, 2_000_000, 1e-4, 12850, 2.31e22, 268),
        ("175B", 96, 12288, 96, 128, 3_200_000, 6e-5, 174600, 3.14e23, 3640),
    ]
    result = []
    for name, layers, width, heads, hd, batch, lr, millions, published, pf in rows:
        exact = 6 * millions * 10**6 * TOKENS
        assert math.isclose(exact, published, rel_tol=0.003)
        assert math.isclose(exact / PF_DAY, pf, rel_tol=0.003)
        result.append({
            "name": name, "layers": layers, "d_model_as_printed": width,
            "heads": heads, "head_dim": hd, "head_projection_width": heads * hd,
            "same_as_residual_width": heads * hd == width,
            "maximum_batch_tokens": batch, "peak_lr": lr,
            "parameter_millions_table_D1": millions,
            "flops_6NT_from_rounded_N_as_decimal_string": str(exact),
            "published_flops": published, "calculated_PF_days": exact / PF_DAY,
            "published_PF_days": pf,
            "ideal_step_lower_bound_if_always_max_batch": math.ceil(TOKENS / batch),
        })
    assert [r["name"] for r in result if not r["same_as_residual_width"]] == ["1.3B", "13B"]
    assert result[-1]["calculated_PF_days"] == 3637.5
    return result


def mixture_diagnostic() -> dict:
    source_rows = [
        ("Common Crawl", 410, 60, 0.44),
        ("WebText2", 19, 22, 2.9),
        ("Books1", 12, 8, 1.9),
        ("Books2", 55, 8, 0.43),
        ("Wikipedia", 3, 3, 3.4),
    ]
    rows = [{
        "source": name, "available_billions": size,
        "published_example_weight_percent": weight, "published_epochs": epochs,
        "naive_300B_times_weight_over_size_NOT_a_correction": 300 * weight / 100 / size,
    } for name, size, weight, epochs in source_rows]
    total = sum(r[2] for r in source_rows)
    assert total == 101
    assert math.isclose(rows[0]["naive_300B_times_weight_over_size_NOT_a_correction"], .44, abs_tol=.01)
    assert not math.isclose(rows[1]["naive_300B_times_weight_over_size_NOT_a_correction"], 2.9, abs_tol=.1)
    return {"rows": rows, "weight_percent_sum": total,
            "caution": "The table says fractions of examples, not exact token shares; rounded entries do not define a corrected sampler."}


def acceptance_rule() -> dict:
    # NumPy 2.5.3 np.random.pareto docstring was read: Lomax PDF a/(1+x)^(a+1).
    # Inverse CDF below uses Python's RNG, NOT NumPy's exact random sequence.
    alpha, seed, count = 9, 200514165, 100_000
    rng = random.Random(seed)
    draws = [math.expm1(-math.log1p(-rng.random()) / alpha) for _ in range(count)]
    rows = []
    for score in (0.0, .25, .5, .75, 1.0):
        probability = (2 - score) ** -alpha
        accepted = sum(x > 1 - score for x in draws)
        observed = accepted / count
        standard_error = math.sqrt(probability * (1 - probability) / count)
        assert abs(observed - probability) <= 6 * standard_error + 1 / count
        rows.append({"score": score, "analytic_acceptance": probability,
                     "accepted_count": accepted, "observed_acceptance": observed,
                     "binomial_standard_error": standard_error})
    assert rows[0]["analytic_acceptance"] == 1 / 512
    assert rows[-1]["accepted_count"] == count
    assert all(a["accepted_count"] <= b["accepted_count"] for a, b in zip(rows, rows[1:]))
    return {"seed": seed, "draw_count": count, "alpha": alpha, "rows": rows,
            "meaning": "Constructed scores verify the sampling formula only; not Common Crawl filtering quality or the original random stream."}


def scoring_rules() -> dict:
    # Constructed log probabilities, not GPT-3 or any trained model outputs.
    candidates = [
        {"name": "A", "conditional_logprobs": [-.4, -.4], "background_logprobs": [-.5, -.5]},
        {"name": "B", "conditional_logprobs": [-.6, -.6, -.6], "background_logprobs": [-1.2, -1.2, -1.2]},
    ]
    for item in candidates:
        logp = math.fsum(item["conditional_logprobs"])
        item["average_log_probability"] = logp / len(item["conditional_logprobs"])
        item["log_probability_ratio"] = logp - math.fsum(item["background_logprobs"])
    mean_winner = max(candidates, key=lambda x: x["average_log_probability"])["name"]
    ratio_winner = max(candidates, key=lambda x: x["log_probability_ratio"])["name"]
    assert mean_winner == "A" and ratio_winner == "B"
    return {"constructed_candidates": candidates, "per_token_winner": mean_winner,
            "probability_ratio_winner": ratio_winner,
            "meaning": "Different scoring rules can rank exactly the same candidates differently."}


def contamination_and_selection() -> dict:
    # Four published rows, Table C.1. Do not silently repair its last column.
    rows = []
    for name, clean, total, all_score, clean_score, printed_relative in [
        ("QuAC", 38, 7353, 44.3, 54.1, 20),
        ("DROP", 638, 9536, 36.5, 29.5, -21),
        ("PIQA", 1312, 1838, 82.3, 79.3, -4),
        ("Winograd", 109, 273, 88.6, 86.2, -3),
    ]:
        rows.append({"task": name, "clean": clean, "total": total,
                     "clean_percent": 100 * clean / total,
                     "all_score": all_score, "clean_score": clean_score,
                     "change_percentage_points": clean_score - all_score,
                     "relative_change_from_printed_scores_percent": 100 * (clean_score - all_score) / all_score,
                     "published_relative_change_percent": printed_relative})
    # A fixed prediction list; the operation only selects rows. It does not train.
    examples = [
        {"id": "easy1", "overlap_flag": True, "correct": True},
        {"id": "easy2", "overlap_flag": True, "correct": True},
        {"id": "hard1", "overlap_flag": False, "correct": True},
        {"id": "hard2", "overlap_flag": False, "correct": False},
    ]
    clean_examples = [r for r in examples if not r["overlap_flag"]]
    all_accuracy = sum(r["correct"] for r in examples) / len(examples)
    clean_accuracy = sum(r["correct"] for r in clean_examples) / len(clean_examples)
    assert all_accuracy == .75 and clean_accuracy == .5
    return {"published_rows": rows, "constructed_examples": examples,
            "constructed_all_accuracy": all_accuracy, "constructed_clean_accuracy": clean_accuracy,
            "meaning": "A score drop after selecting harder examples does not by itself identify memorization; this toy is not a model of the actual contamination rate."}


def human_evaluation_denominators() -> dict:
    participants = [
        {"correct": 1, "wrong": 0, "neutral": 9},
        {"correct": 5, "wrong": 5, "neutral": 0},
    ]
    denominators = [p["correct"] + p["wrong"] for p in participants]
    assert all(d > 0 for d in denominators)
    macro = math.fsum(p["correct"] / d for p, d in zip(participants, denominators)) / len(participants)
    micro = sum(p["correct"] for p in participants) / sum(denominators)
    assert macro == .75 and math.isclose(micro, 6 / 11)
    recruited = [76, 80, 80, 81, 79, 80, 76, 81, 80]
    excluded = [7, 7, 7, 24, 14, 11, 5, 13, 9]
    assert sum(recruited) == 713 and sum(excluded) == 97
    return {"constructed_participants": participants, "mean_individual_non_neutral_accuracy": macro,
            "pooled_non_neutral_accuracy": micro,
            "source_table_E1_recruited_rows": recruited,
            "source_table_E1_excluded_rows": excluded,
            "table_recruited_sum": sum(recruited), "table_retained_sum": sum(recruited) - sum(excluded),
            "body_recruited": 718, "body_retained": 621,
            "caution": "The toy demonstrates denominators only; the paper does not supply participant-level raw observations needed to recreate confidence intervals."}


def packed_document_attention() -> dict:
    tokens = ["甲", "乙", "<eot>", "丙", "丁", "<eot>"]
    documents = [0, 0, 0, 1, 1, 1]
    causal = [[int(j <= i) for j in range(len(tokens))] for i in range(len(tokens))]
    isolated = [[int(j <= i and documents[i] == documents[j]) for j in range(len(tokens))] for i in range(len(tokens))]
    assert causal[3] == [1, 1, 1, 1, 0, 0]
    assert isolated[3] == [0, 0, 0, 1, 0, 0]
    assert all(causal[i][j] == 0 for i in range(6) for j in range(i + 1, 6))
    return {"constructed_tokens_not_GPT_token_ids": tokens,
            "ordinary_causal_allowed_edges": causal,
            "alternative_document_isolation_allowed_edges": isolated,
            "meaning": "Appendix B describes eot delimiters without extra document masks. This illustrates that boundary choice in a dense causal layer, not the entire GPT-3 alternating sparse topology."}


def prompt_design() -> dict:
    # Original task: output the count of items, using a supplied artificial tag.
    # Do not use a character count to claim a real model's token budget.
    demonstrations = [("甲、乙", "两项"), ("丙", "一项")]
    query = "丁、戊、己"
    expected = "三项"
    def build(k: int) -> str:
        if type(k) is not int or not 0 <= k <= len(demonstrations):
            raise ValueError("k must select 0, 1, or 2 available demonstrations")
        chunks = ["按输入列出的项目数回答，只写‘一项’、‘两项’或‘三项’。"]
        chunks.extend(f"输入：{x}\n答案：{y}" for x, y in demonstrations[:k])
        chunks.append(f"输入：{query}\n答案：")
        return "\n\n".join(chunks)
    prompts = [{"K": k, "prompt": build(k)} for k in range(3)]
    assert all(p["prompt"].endswith(f"输入：{query}\n答案：") for p in prompts)
    assert expected not in prompts[0]["prompt"].split("输入：")[-1]
    assert [p["prompt"].count("输入：") - 1 for p in prompts] == [0, 1, 2]
    for bad in (-1, 3, True, 1.0):
        try:
            build(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid K accepted")
    return {"prompts": prompts, "held_out_expected_answer": expected,
            "meaning": "Only prompt construction is executed; no language model was evaluated. Fixed instruction and query isolate the demonstration count in a future controlled experiment."}


def report() -> dict:
    return {
        "scope": "Original CPU arithmetic; published facts and constructed examples explicitly separated.",
        "source": PAPER, "source_pdf_sha256": PDF_SHA,
        "python": platform.python_version(), "dependencies": "Python standard library only",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "source_sections": ["2.1/Table2.1", "2.2/Table2.2", "2.4", "Appendices A/B/C/D/E/G/H"],
        "architecture_and_compute": architecture_and_compute(),
        "mixture_diagnostic": mixture_diagnostic(),
        "acceptance_rule": acceptance_rule(),
        "scoring_rules": scoring_rules(),
        "contamination_and_selection": contamination_and_selection(),
        "human_evaluation_denominators": human_evaluation_denominators(),
        "packed_document_attention": packed_document_attention(),
        "prompt_design": prompt_design(),
        "checks": "Eight probe groups completed; assertions verify formulas and constructed-case behavior, not the paper's empirical claims.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Create a new JSON file; parent must exist.")
    args = parser.parse_args()
    text = json.dumps(report(), ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output is None:
        print(text, end="")
    else:
        with args.output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
