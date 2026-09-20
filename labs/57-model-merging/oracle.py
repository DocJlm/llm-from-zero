"""Independent named-matrix forward and Decimal metric audit of saved records.

This does not reconstruct every merge algorithm. mechanisms checks and the
protocol verifier cover those; this file checks saved model outputs/reductions.
"""
from __future__ import annotations
from decimal import Decimal, localcontext
from fractions import Fraction as F
import json
import math
from pathlib import Path


def named_forward(values, features):
    p = list(map(F, values))
    x = list(map(F, features))
    if len(p) != 9 or len(x) != 2:
        raise ValueError("Invalid oracle shape")
    matrix, hidden_bias, readout = [p[:2], p[2:4]], p[4:6], p[6:8]
    hidden = []
    for coefficients, offset in zip(matrix, hidden_bias):
        activation = sum((a*b for a, b in zip(coefficients, x)), offset)
        hidden.append(activation if activation > 0 else F(0))
    return sum((a*b for a, b in zip(readout, hidden)), p[8])


def decimal_metrics(margin, label):
    margin = F(margin)
    with localcontext() as ctx:
        ctx.prec = 70
        z = Decimal(margin.numerator)/Decimal(margin.denominator)
        exp_z = z.exp()
        return float(exp_z/(1+exp_z)), float((1+exp_z).ln()-label*z)


def near(a, b):
    assert type(b) is float and math.isfinite(b) and math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12), (a, b)


def audit_scores(candidate, saved, fixture, phase):
    count = 0
    for task in ("target", "retention"):
        input_rows = fixture["datasets"][f"{task}_{phase}"]["rows"]
        results = saved["scores"][task]
        assert len(results["rows"]) == len(input_rows) == 16
        counts, correct, losses = {}, {}, {}
        for expected_input, row in zip(input_rows, results["rows"]):
            for field in ("id", "group", "x", "label"):
                assert row[field] == expected_input[field], field
            if candidate["kind"] == "single":
                z = named_forward(candidate["parameters"], expected_input["x"])
            else:
                branches = candidate["ensemble_parameters"]
                z = sum((named_forward(p, expected_input["x"]) for p in branches), F(0))/len(branches)
            assert row["logits"] == ["0", str(z)]
            prediction = 1 if z > 0 else 0
            assert type(row["prediction"]) is int and row["prediction"] == prediction
            is_correct = prediction == expected_input["label"]
            assert type(row["correct"]) is bool and row["correct"] == is_correct
            prob, ce = decimal_metrics(z, expected_input["label"])
            near(prob, row["probability_class1"])
            near(ce, row["cross_entropy"])
            group = expected_input["group"]
            counts[group] = counts.get(group, 0)+1
            correct[group] = correct.get(group, 0)+int(is_correct)
            losses.setdefault(group, []).append(ce)
            count += 1
        total_correct = sum(correct.values())
        assert results["count"] == 16 and results["correct"] == total_correct
        assert results["accuracy"] == str(F(total_correct, 16))
        macro = sum((F(correct[g], counts[g]) for g in counts), F(0))/len(counts)
        assert results["macro_accuracy"] == str(macro)
        near(math.fsum(v for xs in losses.values() for v in xs)/16, results["mean_cross_entropy"])
        assert set(results["groups"]) == set(counts)
        for group in counts:
            s = results["groups"][group]
            assert s["count"] == counts[group] and s["correct"] == correct[group]
            assert s["accuracy"] == str(F(correct[group], counts[group]))
            near(math.fsum(losses[group])/counts[group], s["mean_cross_entropy"])
    return count


def audit_saved(directory):
    directory=Path(directory)
    fixture=json.loads((Path(__file__).resolve().parent/"fixture.json").read_text(encoding="utf-8"))
    selection=json.loads((directory/"selection.json").read_text(encoding="utf-8"))
    holdout=json.loads((directory/"holdout.json").read_text(encoding="utf-8"))
    counts={"validation_rows": 0, "holdout_rows": 0}
    for row in selection["validation_evaluations"]:
        counts["validation_rows"] += audit_scores(selection["candidate_models"][row["candidate_id"]], row, fixture, "validation")
    for row in holdout["results"]:
        counts["holdout_rows"] += audit_scores(selection["candidate_models"][row["resolved_candidate_id"]], row, fixture, "holdout")
    assert counts == {"validation_rows": 800, "holdout_rows": 384}
    return {"status": "independent_saved_row_and_metric_audit_passed", **counts, "scope": "Named-matrix Fraction forward and 70-digit Decimal sigmoid/CE plus group reductions. Not an independent implementation of all merge algorithms or temporal gate security."}


if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("directory")
    print(json.dumps(audit_saved(p.parse_args().directory)))
