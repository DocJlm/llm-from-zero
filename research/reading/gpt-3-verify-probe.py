"""Independently inspect the saved research report and CLI behavior.

No GPT-3 training/evaluation is performed. This verifier does not import the
report producer, and uses Decimal and Fraction for selected exact recomputations.
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "gpt-3-evidence-probe.py"
SAVED = HERE / "gpt-3-evidence-probe.json"


def main() -> None:
    raw = SAVED.read_bytes()
    data = json.loads(raw)
    assert data["script_sha256"] == hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
    pdf = ROOT / ".references/papers/gpt-3-v4/source.pdf"
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == data["source_pdf_sha256"]

    models = data["architecture_and_compute"]
    assert len(models) == 8
    for row in models:
        n = Decimal(row["parameter_millions_table_D1"]) * Decimal(1_000_000)
        flops = n * Decimal(300_000_000_000) * 6
        assert flops == Decimal(row["flops_6NT_from_rounded_N_as_decimal_string"])
        assert float(flops / Decimal(86_400_000_000_000_000_000)) == row["calculated_PF_days"]
        assert row["head_projection_width"] == row["heads"] * row["head_dim"]
    assert models[3]["head_projection_width"] == 3072 and models[3]["d_model_as_printed"] == 2048
    assert models[6]["head_projection_width"] == 5120 and models[6]["d_model_as_printed"] == 5140

    mix = data["mixture_diagnostic"]
    assert sum(r["published_example_weight_percent"] for r in mix["rows"]) == 101
    web = mix["rows"][1]
    assert abs(web["naive_300B_times_weight_over_size_NOT_a_correction"] - float(Fraction(66, 19))) < 1e-14
    assert web["published_epochs"] == 2.9

    # Integrating 9/(x+1)^10 above threshold t gives (1+t)^-9.
    for row in data["acceptance_rule"]["rows"]:
        score = Fraction(str(row["score"]))
        probability = (2 - score) ** -9
        assert abs(row["analytic_acceptance"] - float(probability)) < 1e-15
        assert row["observed_acceptance"] == row["accepted_count"] / 100_000

    scores = data["scoring_rules"]["constructed_candidates"]
    lengths = [len(r["conditional_logprobs"]) for r in scores]
    assert lengths == [2, 3]
    assert abs(scores[0]["average_log_probability"] + .4) < 1e-15
    assert abs(scores[1]["log_probability_ratio"] - 1.8) < 1e-15
    assert data["scoring_rules"]["per_token_winner"] != data["scoring_rules"]["probability_ratio_winner"]

    contamination = data["contamination_and_selection"]
    for r in contamination["published_rows"]:
        change = (Decimal(str(r["clean_score"])) - Decimal(str(r["all_score"]))) * 100 / Decimal(str(r["all_score"]))
        assert abs(float(change) - r["relative_change_from_printed_scores_percent"]) < 1e-13
    flags = contamination["constructed_examples"]
    assert Fraction(sum(r["correct"] for r in flags), len(flags)) == Fraction(3, 4)
    clean = [r for r in flags if not r["overlap_flag"]]
    assert Fraction(sum(r["correct"] for r in clean), len(clean)) == Fraction(1, 2)

    human = data["human_evaluation_denominators"]
    proportions = [Fraction(r["correct"], r["correct"] + r["wrong"]) for r in human["constructed_participants"]]
    assert sum(proportions) / len(proportions) == Fraction(3, 4)
    assert human["table_recruited_sum"] == 713 and human["table_retained_sum"] == 616
    assert human["body_recruited"] - human["table_recruited_sum"] == 5

    mask = data["packed_document_attention"]["ordinary_causal_allowed_edges"]
    isolated = data["packed_document_attention"]["alternative_document_isolation_allowed_edges"]
    assert [sum(r) for r in mask] == [1, 2, 3, 4, 5, 6]
    assert [sum(r) for r in isolated] == [1, 2, 3, 1, 2, 3]
    assert [r["K"] for r in data["prompt_design"]["prompts"]] == [0, 1, 2]

    # Re-running default CLI emits the same content; asking to overwrite fails.
    run = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], text=True,
                         encoding="utf-8", capture_output=True, check=True)
    assert json.loads(run.stdout) == data
    collision = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), "--output", str(SAVED)],
                               text=True, encoding="utf-8", capture_output=True)
    assert collision.returncode != 0 and "FileExistsError" in collision.stderr
    assert SAVED.read_bytes() == raw
    print("PASS: 8 evidence groups independently recomputed; default CLI repeatable; existing output preserved.")
    print("No language-model weights, training outcomes, API calls, or benchmark replications are claimed.")
    print("Report SHA256:", hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
