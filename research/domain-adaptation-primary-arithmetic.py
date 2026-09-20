"""Original stdlib arithmetic for the fixed ACL 2020 paper; no model execution.

Values transcribed from visually read tables 5, 7, 9, 12. Run from any cwd.
An existing output is verified, never silently overwritten.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "research/reading/domain-adaptation-primary-arithmetic.json"


def run():
    checks = []

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)

    # Columns: baseline, DAPT, TAPT, DAPT then TAPT. F1 points, not fractions.
    table5 = {
        "ChemProt": [81.9, 84.2, 82.6, 84.4],
        "RCT": [87.2, 87.6, 87.7, 87.8],
        "ACL-ARC": [63.0, 75.4, 67.4, 75.6],
        "SciERC": [77.3, 80.8, 79.3, 81.3],
        "Hyperpartisan": [86.6, 88.2, 90.4, 90.0],
        "AGNews": [93.9, 93.9, 94.5, 94.6],
        "Helpfulness": [65.1, 66.5, 68.5, 68.7],
        "IMDb": [95.0, 95.4, 95.5, 95.6],
    }
    deltas = {name: {"dapt_minus_base": round(v[1] - v[0], 2),
                     "tapt_minus_base": round(v[2] - v[0], 2),
                     "combined_minus_tapt": round(v[3] - v[2], 2)}
              for name, v in table5.items()}
    combined_strict_best = [name for name, v in table5.items()
                            if v[3] > max(v[:3])]
    check("combined_strict_best_7_of_8_rounded_means", len(combined_strict_best) == 7)
    check("hyperpartisan_counterexample", deltas["Hyperpartisan"]["combined_minus_tapt"] == -0.4)
    check("ag_news_dapt_tie", deltas["AGNews"]["dapt_minus_base"] == 0)

    matrix12 = {
        "base": [1.19, 1.32, 1.63, 1.08, 2.10],
        "biomed": [1.63, .99, 1.63, 1.69, 2.59],
        "cs": [1.82, 1.43, 1.34, 1.92, 2.78],
        "news": [1.33, 1.50, 1.82, 1.16, 2.16],
        "reviews": [2.07, 2.23, 2.44, 2.27, 1.93],
    }
    pt_delta = {name: round(row[0] - matrix12["base"][0], 2)
                for name, row in matrix12.items() if name != "base"}
    own_delta = {name: round(matrix12[name][i] - matrix12["base"][i], 2)
                 for i, name in enumerate(["biomed", "cs", "news", "reviews"], 1)}
    check("all_four_dapt_pt_proxy_losses_increase", all(x > 0 for x in pt_delta.values()))
    check("news_own_loss_increases", own_delta["news"] == .08)

    budget = {
        "storage_ratio_decimal_GB_to_KB": 47 * 10**9 / (80 * 10**3),
        "storage_ratio_if_GiB_and_KiB": 47 * 2**30 / (80 * 2**10),
        "rounded_step_ratio_DAPT_to_TAPT": 12500 / 200,
        "nominal_TAPT_updates_100_passes_500_examples_batch256": 100 * 500 / 256,
        "nominal_curated_updates_100_passes_180K_batch2048": 100 * 180000 / 2048,
        "nominal_NN500_updates_100_passes_185K_batch2048": 100 * 185000 / 2048,
        "nominal_DAPT_sequence_exposures_12500_times2048": 12500 * 2048,
        "naive_sum_of_rounded_steps_12500_plus200": 12500 + 200,
        "published_combined_rounded_steps": 12600,
        "RCT500_label_share_of_config180040_percent": 100 * 500 / 180040,
        "curated83_4_share_of_full87_8_F1_percent": 100 * 83.4 / 87.8,
    }
    check("storage_decimal_587500", budget["storage_ratio_decimal_GB_to_KB"] == 587500)
    check("neither_unit_convention_yields_5_8million", max(budget["storage_ratio_decimal_GB_to_KB"], budget["storage_ratio_if_GiB_and_KiB"]) < 650000)
    check("step_ratio_62_point5", budget["rounded_step_ratio_DAPT_to_TAPT"] == 62.5)
    check("label_share_less_than_point3_percent", budget["RCT500_label_share_of_config180040_percent"] < .3)
    check("95_percent_is_ratio_of_F1_scores", 94.9 < budget["curated83_4_share_of_full87_8_F1_percent"] < 95.1)
    check("rounded_combined_steps_do_not_add_exactly", budget["naive_sum_of_rounded_steps_12500_plus200"] != budget["published_combined_rounded_steps"])

    # Original toy: same-position MLM labels, selected positions 1 and 3, no shift.
    original = [4, 7, 2, 9]
    selected = {1, 3}
    labels = [token if i in selected else -100 for i, token in enumerate(original)]
    probs_at_correct_original = [.01, .5, .99, .25]
    masked_mean = -sum(math.log(probs_at_correct_original[i]) for i in selected) / len(selected)
    padded_positions = 2
    padded_mean = -sum(math.log(probs_at_correct_original[i]) for i in selected) / len(selected)
    objective = {
        "original": original, "selected_zero_based_positions": sorted(selected),
        "same_position_labels": labels, "selected_target_probabilities": [.5, .25],
        "mean_masked_nll_nats": masked_mean,
        "exp_mean_masked_nll_not_ar_sequence_perplexity": math.exp(masked_mean),
        "loss_after_adding_two_ignored_padding_positions": padded_mean,
        "selection_probability": .15,
        "mask_token_replacement_probability": .15 * .8,
        "random_replacement_probability": .15 * .2 * .5,
        "selected_but_unchanged_probability": .15 * .2 * .5,
        "no_selected_targets_for_4_eligible_tokens_independent_bernoulli": .85**4,
        "padding_positions": padded_positions,
    }
    check("MLM_targets_stay_at_original_positions", labels == [-100, 7, -100, 9])
    check("MLM_mean_matches_log_of_product", math.isclose(masked_mean, -math.log(.5 * .25) / 2))
    check("ignored_padding_not_in_loss_denominator", math.isclose(padded_mean, masked_mean))
    check("masked_conditional_index_sqrt8", math.isclose(math.exp(masked_mean), math.sqrt(8)))
    check("replacement_branches_sum_to_selection_probability", math.isclose(.15 * .8 + .15 * .2 * .5 * 2, .15))
    check("bernoulli_has_nonzero_empty_target_probability", 0 < .85**4 < 1)

    # Original two-query, four-document retrieval. No embedding/model inference.
    docs = {"A": [1., 0.], "B": [10., 10.], "C": [.9, .1], "D": [0., 1.]}
    queries = [[1., 0.], [.95, .05]]

    def dot(a, b):
        return sum(x * y for x, y in zip(a, b))

    def cosine(a, b):
        return dot(a, b) / math.sqrt(dot(a, a) * dot(b, b))

    dot_rank = sorted(docs, key=lambda key: -dot(queries[0], docs[key]))
    cosine_rank = sorted(docs, key=lambda key: -cosine(queries[0], docs[key]))
    neighbor_lists = [sorted(docs, key=lambda key: -cosine(q, docs[key]))[:2] for q in queries]
    selected_union = sorted(set().union(*map(set, neighbor_lists)))
    selection = {"documents": docs, "queries": queries,
                 "raw_dot_rank_first_query": dot_rank,
                 "cosine_rank_first_query": cosine_rank,
                 "two_neighbors_per_query": neighbor_lists,
                 "unique_selected_ids": selected_union,
                 "number_of_neighbor_slots": 4, "number_of_unique_ids": len(selected_union),
                 "vocab_A": ["a", "b", "c", "d"], "vocab_B": ["c", "d", "e", "f"],
                 "jaccard_vocab_overlap": 2 / 6, "intersection_fraction_each_vocab": 2 / 4}
    check("normalization_changes_retrieval_ranking", dot_rank[0] == "B" and cosine_rank[0] == "A")
    check("shared_neighbors_reduce_unique_pool", selected_union == ["A", "C"] and len(selected_union) < 4)
    check("jaccard_not_fraction_of_either_vocab", not math.isclose(2 / 6, 2 / 4))

    # Exhaustive two-item reservoir example, algebraic copy of the index bound only.
    # No import of the old AllenNLP reader and no claim this was used for paper RCT-500.
    legacy_choices = list(range(0, 1))  # np.random.randint(0,index), index=1.
    corrected_choices = list(range(0, 2))
    legacy_second_probability = sum(i < 1 for i in legacy_choices) / len(legacy_choices)
    corrected_second_probability = sum(i < 1 for i in corrected_choices) / len(corrected_choices)
    check("optional_reader_reservoir_upper_bound_counterexample", legacy_second_probability == 1 and corrected_second_probability == .5)

    return {
        "schema": "domain-adaptation-primary-arithmetic-v1",
        "scope": "Transcribed paper arithmetic and original deterministic toys; no training, accuracy, runtime or memory measurements.",
        "paper_sha256": "0b6eefb84456ba7ee0b5280ca8bf11be431dd6dc40329bb95fb419a153da214d",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "table5_columns": ["base", "DAPT", "TAPT", "DAPT_then_TAPT"],
        "table5": table5, "table5_deltas": deltas,
        "combined_strict_best_rounded_means": combined_strict_best,
        "table12_columns": ["PT_proxy", "biomed", "cs", "news", "reviews"],
        "table12": matrix12, "pt_proxy_loss_deltas": pt_delta, "own_domain_loss_deltas": own_delta,
        "budget_and_label_arithmetic": budget, "objective_toy": objective, "selection_toy": selection,
        "optional_reader_reservoir_toy": {"legacy_second_probability": legacy_second_probability,
                                          "corrected_second_probability": corrected_second_probability},
        "checks_passed": checks, "check_count": len(checks),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT)
    args = parser.parse_args()
    result = run()
    encoded = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if args.output.exists():
        if args.output.read_bytes() != encoded:
            raise SystemExit("Refusing to overwrite a different existing report")
        status = "verified_existing_identical"
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("xb") as handle:
            handle.write(encoded)
        status = "created"
    print(json.dumps({"status": status, "checks": result["check_count"],
                      "path": str(args.output.resolve()),
                      "sha256": hashlib.sha256(encoded).hexdigest()}))


if __name__ == "__main__":
    main()
