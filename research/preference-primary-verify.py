"""Verify DPO research provenance and independently recalculate saved arithmetic.

Does not import or execute the upstream repository. Default only prints a report;
--output exclusively creates a new validation JSON. Alternate-cwd verification
runs our own arithmetic program with no output file; overwrite test must fail.
"""
from __future__ import annotations
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "research/preference-primary-arithmetic.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def near(a, b, tolerance=2e-10):
    assert abs(a - b) <= tolerance, (a, b)


def verify():
    saved = json.loads(REPORT.read_text(encoding="utf-8"))
    for name, expected in saved["sources"].items():
        assert sha(ROOT / name) == expected, name
    paper = json.loads((ROOT / "research/manifests/preference-primary-dpo-v3.json").read_text(encoding="utf-8"))
    code = json.loads((ROOT / "research/manifests/preference-primary-code.json").read_text(encoding="utf-8"))
    source_records = [paper["pdf"], paper["abstract"]]
    for page in paper["pages"]:
        source_records.extend([page["text"], page["image"]])
    source_records.extend(code["files"])
    for item in source_records:
        path = ROOT / item["path"]
        assert path.stat().st_size == item["bytes"]
        assert sha(path) == item["sha256"], item["path"]
    ledger = [json.loads(line) for line in (ROOT / "research/reading/preference-primary-reading.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(ledger) == 40
    assert len({item["path"] for item in ledger}) == 40
    for row in ledger:
        for key in ("repository", "commit", "path", "status", "read_scope", "knowledge_points", "writing_observations", "technical_caveats", "course_mapping"):
            assert row[key], (row["path"], key)
    assert sum(row.get("visual_inspected", False) for row in ledger) == 22
    assert sum(row["material_kind"] == "bibliography" for row in ledger) == 4
    # A separate exact finite set calculation: exp(r/beta)=[1,2,4].
    reference = [Fraction(1,2), Fraction(1,4), Fraction(1,4)]
    multipliers = [1,2,4]
    unnormalized = [q * m for q, m in zip(reference, multipliers)]
    z = sum(unnormalized)
    policy = [x / z for x in unnormalized]
    assert z == 2 and policy == [Fraction(1,4), Fraction(1,4), Fraction(1,2)]
    # Independent bounded exp/log formula on the recorded B4T5V4 logits.
    tensor = saved["sequence_logits"]
    labels = tensor["labels"]
    def sequence_sums(logits):
        values = []
        for b in range(4):
            total = 0.0
            for t in range(1, 5):
                target = labels[b][t]
                if target != -100:
                    row = logits[b][t - 1]
                    probability = math.exp(row[target]) / sum(math.exp(x) for x in row)
                    total += math.log(probability)
            values.append(total)
        return values
    policy_sums = sequence_sums(tensor["policy"])
    reference_sums = sequence_sums(tensor["reference"])
    for actual, expected in zip(policy_sums, tensor["policy_sequence_logps"]):
        near(actual, expected)
    for actual, expected in zip(reference_sums, tensor["reference_sequence_logps"]):
        near(actual, expected)
    def tensor_objective(logits):
        current = sequence_sums(logits)
        margins = [tensor["beta"] * ((current[i] - current[i+2]) - (reference_sums[i] - reference_sums[i+2])) for i in range(2)]
        return sum(math.log(1 + math.exp(-m)) for m in margins) / 2
    near(tensor_objective(tensor["policy"]), tensor["pair_mean_loss"])
    max_fd = 0.0
    for b in range(4):
        for t in range(5):
            for v in range(4):
                rows = tensor["policy"]
                original = rows[b][t][v]
                h = 2e-5  # intentionally different from the author arithmetic h
                rows[b][t][v] = original + h
                positive = tensor_objective(rows)
                rows[b][t][v] = original - h
                negative = tensor_objective(rows)
                rows[b][t][v] = original
                gradient = (positive - negative) / (2*h)
                expected = tensor["gradients"][b][t][v]
                near(gradient, expected)
                max_fd = max(max_fd, abs(gradient - expected))
    # The corrected coefficient, A4 printed coefficient and literal Eq21 disagree.
    scalar = saved["paper_gradient_comparison"]
    expected = -0.7 / (1 + math.exp(scalar["margin"]))
    near(expected, scalar["fd_log_pw"])
    assert scalar["appendix_eq21_derivative"] > 0
    assert abs(scalar["appendix_final_coefficient"] - expected) > .3
    decline = saved["chosen_probability_decline"]
    for theta_key, probs_key, loss_key in (("theta", "probabilities_before", "loss_before"), ("next_theta", "probabilities_after", "loss_after")):
        theta = decline[theta_key]
        denominator = math.exp(-theta) + math.exp(-3*theta) + 1
        values = [math.exp(-theta)/denominator, math.exp(-3*theta)/denominator, 1/denominator]
        for actual, expected in zip(values, decline[probs_key]):
            near(actual, expected)
        near(math.log(1 + values[1]/values[0]), decline[loss_key])
    assert decline["probabilities_after"][0] < decline["probabilities_before"][0]
    assert decline["loss_after"] < decline["loss_before"]
    micro = saved["unequal_microbatches"]
    near(sum(micro["pair_losses"])/4, micro["full_loss"])
    near(sum(micro["pair_gradients"])/4, micro["full_gradient"])
    assert abs(micro["incorrect_equal_batch_gradient"] - micro["full_gradient"]) > .01
    count = saved["paper_counts"]
    assert sum(count["by_condition_before_ties"]) == 600
    assert sum(count["by_condition_non_tie"]) + count["ties"] == 600
    # Historical first-run report had only an incorrect descriptive check label.
    initial = json.loads((ROOT / "research/preference-primary-arithmetic-initial.json").read_text(encoding="utf-8"))
    final_for_compare = json.loads(REPORT.read_text(encoding="utf-8"))
    for collection in (initial, final_for_compare):
        collection.pop("sources")
        collection["checks"] = ["coordinate-label-removed" if "prescribed-logit coordinate differences" in x else x for x in collection["checks"]]
    assert initial == final_for_compare
    # Run from a different working directory without creating any output there.
    script = ROOT / "research/preference-primary-arithmetic.py"
    cwd = ROOT / ".references/preference-primary"
    execution = subprocess.run([sys.executable, "-X", "utf8", str(script)], cwd=cwd, capture_output=True, text=True, encoding="utf-8", check=True)
    assert json.loads(execution.stdout) == json.loads(REPORT.read_text(encoding="utf-8"))
    before = sha(REPORT)
    refused = subprocess.run([sys.executable, "-X", "utf8", str(script), "--output", str(REPORT)], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    assert refused.returncode != 0 and "FileExistsError" in refused.stderr
    assert sha(REPORT) == before
    return {"kind": "research validation, not model or GPU evaluation", "source_sha_checks": len(source_records),
            "ledger_records": 40, "paper_text_pages": 27, "visually_inspected_pages": 22,
            "bibliography_only_pages": 4, "selected_code_and_config_files": 13,
            "exact_fraction_gibbs": {"z": str(z), "policy": [str(x) for x in policy]},
            "independent_prescribed_logit_coordinates": 80, "independent_fd_step": 2e-5,
            "independent_fd_max_absolute_error": max_fd, "alternate_cwd_report_equal": True,
            "overwrite_refused_and_report_sha_unchanged": True, "report_sha256": before,
            "initial_report_numeric_results_unchanged": True,
            "scope_note": "Script verifies structure/hashes and arithmetic; actual reading and interpretation are separately recorded observations, not proven by counters."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify()
    text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    print(text, end="")


if __name__ == "__main__":
    main()
