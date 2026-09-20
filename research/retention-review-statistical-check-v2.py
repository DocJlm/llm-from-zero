"""Recompute synthetic examples for the retention chapter; no empirical model results.

Run from the project root with Python 3.12 or another modern Python 3:
    python research/retention-review-statistical-check-v2.py --output NEW_RESULT.json
Version 2 preserves the version 1 arithmetic and fixed inputs.
An explicit new output path is required; existing files are never overwritten.
All arithmetic uses the standard library.
"""

import argparse
from fractions import Fraction
import json
from pathlib import Path


# Fixed task-provided inputs. These are deliberately synthetic, not test logs.
PAIRED_INPUTS = {
    "old": {"both_correct": 5, "before_only": 3, "after_only": 2, "both_wrong": 2},
    "new": {"both_correct": 1, "before_only": 0, "after_only": 3, "both_wrong": 0},
}
REFUSAL_INPUTS = {
    "answerable_n": 12,
    "unanswerable_n": 4,
    "before": {
        "answerable": {"correct_answer": 8, "wrong_answer": 2, "refusal": 2},
        "unanswerable": {"correct_refusal": 1, "wrong_answer": 3},
    },
    "after": {
        "answerable": {"correct_answer": 6, "wrong_answer": 0, "refusal": 6},
        "unanswerable": {"correct_refusal": 3, "wrong_answer": 1},
    },
}
ZERO_ERROR_INPUTS = {"n": 20, "observed_errors": 0, "alpha": 0.05}


def ratio(numerator, denominator):
    value = Fraction(numerator, denominator)
    return {
        "numerator": numerator,
        "denominator": denominator,
        "fraction": str(value),
        "decimal": float(value),
        "percent": float(value * 100),
    }


def paired_metrics(counts):
    total = sum(counts.values())
    before = counts["both_correct"] + counts["before_only"]
    after = counts["both_correct"] + counts["after_only"]
    gain = counts["after_only"]
    loss = counts["before_only"]
    assert after - before == gain - loss
    return {
        "n": total,
        "before_accuracy": ratio(before, total),
        "after_accuracy": ratio(after, total),
        "net_accuracy_change": ratio(gain - loss, total),
        "retention_among_previously_correct": ratio(counts["both_correct"], before),
        "loss_among_previously_correct": ratio(loss, before),
        "gain_count": gain,
        "loss_count": loss,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New JSON path; refuse existing files.")
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Refusing to overwrite existing output: {args.output}")

    paired = {name: paired_metrics(counts) for name, counts in PAIRED_INPUTS.items()}
    totals = {
        key: sum(counts[key] for counts in PAIRED_INPUTS.values())
        for key in PAIRED_INPUTS["old"]
    }
    paired["pooled_micro"] = paired_metrics(totals)
    macro_before = sum(
        (Fraction(paired[name]["before_accuracy"]["numerator"], paired[name]["n"]) for name in PAIRED_INPUTS),
        Fraction(0),
    ) / len(PAIRED_INPUTS)
    macro_after = sum(
        (Fraction(paired[name]["after_accuracy"]["numerator"], paired[name]["n"]) for name in PAIRED_INPUTS),
        Fraction(0),
    ) / len(PAIRED_INPUTS)
    macro_change = macro_after - macro_before
    paired["macro_equal_task_weight"] = {
        "before_accuracy": ratio(macro_before.numerator, macro_before.denominator),
        "after_accuracy": ratio(macro_after.numerator, macro_after.denominator),
        "net_accuracy_change": ratio(macro_change.numerator, macro_change.denominator),
    }
    for phase in ("before", "after"):
        weighted = sum(
            Fraction(paired[name][f"{phase}_accuracy"]["numerator"], paired[name]["n"])
            * Fraction(paired[name]["n"], paired["pooled_micro"]["n"])
            for name in PAIRED_INPUTS
        )
        assert weighted == Fraction(paired["pooled_micro"][f"{phase}_accuracy"]["numerator"], 16)

    refusal = {}
    answerable_n = REFUSAL_INPUTS["answerable_n"]
    unanswerable_n = REFUSAL_INPUTS["unanswerable_n"]
    for phase in ("before", "after"):
        a = REFUSAL_INPUTS[phase]["answerable"]
        u = REFUSAL_INPUTS[phase]["unanswerable"]
        assert sum(a.values()) == answerable_n
        assert sum(u.values()) == unanswerable_n
        answered = a["correct_answer"] + a["wrong_answer"]
        answered_all = answered + u["wrong_answer"]
        all_n = answerable_n + unanswerable_n
        refusal[phase] = {
            "conditional_answer_accuracy_on_answerable": ratio(a["correct_answer"], answered),
            "coverage_on_answerable": ratio(answered, answerable_n),
            "all_answerable_accuracy": ratio(a["correct_answer"], answerable_n),
            "correct_refusal_rate_on_unanswerable": ratio(u["correct_refusal"], unanswerable_n),
            "wrong_refusal_rate_on_answerable": ratio(a["refusal"], answerable_n),
            "wrong_answer_rate_on_unanswerable": ratio(u["wrong_answer"], unanswerable_n),
            "pooled_refusal_rate": ratio(a["refusal"] + u["correct_refusal"], all_n),
            "pooled_conditional_answer_accuracy": ratio(a["correct_answer"], answered_all),
            "pooled_coverage": ratio(answered_all, all_n),
            "pooled_correct_answer_or_correct_refusal": ratio(a["correct_answer"] + u["correct_refusal"], all_n),
        }
        assert Fraction(a["correct_answer"], answered) * Fraction(answered, answerable_n) == Fraction(a["correct_answer"], answerable_n)

    n = ZERO_ERROR_INPUTS["n"]
    alpha = ZERO_ERROR_INPUTS["alpha"]
    upper = 1.0 - alpha ** (1.0 / n)
    inversion = (1.0 - upper) ** n
    assert abs(inversion - alpha) < 1e-14
    output = {
        "data_status": "synthetic task-provided counts; not empirical model evaluation",
        "inputs": {"paired": PAIRED_INPUTS, "refusal": REFUSAL_INPUTS, "zero_error": ZERO_ERROR_INPUTS},
        "paired_metrics": paired,
        "refusal_metrics": refusal,
        "zero_error_bound": {
            "assumptions": "20 independent identically distributed Bernoulli error indicators with fixed error probability p",
            "one_sided_confidence_level": 1.0 - alpha,
            "upper_error_probability": upper,
            "upper_error_probability_percent": 100.0 * upper,
            "zero_error_probability_at_upper": inversion,
            "inversion_target": alpha,
            "absolute_inversion_residual": abs(inversion - alpha),
        },
    }
    try:
        with args.output.open("x", encoding="utf-8") as result_file:
            result_file.write(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
    except FileExistsError:
        parser.error(f"Refusing to overwrite existing output: {args.output}")
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
