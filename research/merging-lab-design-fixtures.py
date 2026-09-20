"""Freeze proposed Lab57 inputs only; no candidate merge/forward/scoring is implemented."""
from __future__ import annotations
from fractions import Fraction
import hashlib
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/reading/merging-lab-design-fixture.json"


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def main():
    if OUT.exists():
        raise FileExistsError(OUT)
    order = ["W00", "W01", "W10", "W11", "h_bias0", "h_bias1", "v0", "v1", "out_bias"]
    definition = {
        "id": "original-two-input-two-relu-one-margin-v1",
        "coordinate_order": order,
        "shape": {"W": [2, 2], "h_bias": [2], "v": [2], "out_bias": []},
        "formula": "h=relu(W*x+h_bias); z=v[0]*h[0]+v[1]*h[1]+out_bias; logits=[0,z]",
        "prediction": "1 iff exact rational z>0, else 0",
        "arithmetic": "fractions.Fraction for all model/merge arithmetic; float conversion only for stable logistic probability/CE",
        "class_order": ["0", "1"],
        "meaning": "Original mechanism model, not a tokenizer, language model, or trained human preference predictor.",
    }
    base = {"schema": "lab57-model-fixture-v1", "id": "base", "model_definition_sha256": digest(definition), "coordinate_order": order, "values": ["1", "0", "0", "1", "0", "0", "1", "-1", "0"], "origin": "hand_constructed", "training_performed": False}
    base_sha = digest(base)
    raw_models = {
        "a": ["1", "1/4", "0", "1", "1/8", "0", "5/4", "-3/4", "1/8"],
        "b": ["1", "0", "1/4", "1", "0", "1/8", "3/4", "-5/4", "-1/8"],
        "c": ["3/4", "-1/2", "-1/4", "5/4", "-1/4", "1/4", "-1/2", "3/2", "1/4"],
    }
    models = []
    for name, values in raw_models.items():
        assert len(values) == len(order) and all(Fraction(v).denominator > 0 for v in values)
        models.append({"schema": "lab57-model-fixture-v1", "id": name, "base_identity_sha256": base_sha, "model_definition_sha256": digest(definition), "coordinate_order": order, "values": values, "origin": "hand_constructed_from_common_base_for_mechanism_example", "training_performed": False})
    grids = {
        "target_validation": ["-3/2", "-1/2", "1/2", "3/2"],
        "retention_validation": ["-2", "-1", "1", "2"],
        "target_holdout": ["-7/4", "-3/4", "3/4", "7/4"],
        "retention_holdout": ["-15/8", "-7/8", "7/8", "15/8"],
    }
    datasets = {}
    all_pairs = set()
    for name, values in grids.items():
        rows = []
        for index, (u, v) in enumerate(itertools.product(values, repeat=2)):
            x, y = Fraction(u), Fraction(v)
            pair = (x, y)
            assert pair not in all_pairs
            all_pairs.add(pair)
            # Data labels from published, hand-chosen policies; not model evaluation.
            label = int(x-y+Fraction(1,2)*x*y > 0) if name.startswith("target_") else int(max(x,0)-max(y,0) > 0)
            rows.append({"id": f"{name}-{index:02d}", "x": [u, v], "group": "positive_x0" if x>0 else "negative_x0", "label": label})
        assert len(rows) == 16 and sum(r["group"] == "positive_x0" for r in rows) == 8
        datasets[name] = {"policy": "target_interaction_rule" if name.startswith("target_") else "original_retention_rule", "rows": rows}
    payload = {
        "status": "proposed_design_inputs_only_not_approved_or_executed_lab",
        "schema": "lab57-design-fixture-v1",
        "model_definition": definition,
        "base": base,
        "base_identity_sha256": base_sha,
        "source_models": models,
        "policies": {
            "target_interaction_rule": "label=1 iff x0-x1+(1/2)*x0*x1>0, else 0",
            "original_retention_rule": "label=1 iff max(x0,0)-max(x1,0)>0, else 0",
            "disclosure": "Synthetic labels are publicly determined by this design, known to the author. Heldout means deferred program evaluation after selection; it is not a blind human study, unseen natural-language knowledge, or statistical independence from the published generating rule.",
        },
        "datasets": datasets,
        "protocol": {
            "source_ids": ["a", "b", "c"],
            "task_arithmetic_lambdas": ["1/3", "1/2", "1"],
            "ties_keep_fractions": ["1/3", "2/3", "1"],
            "ties_lambdas": ["1/2", "1"],
            "ties_trim": "Global nine-coordinate vector for each model; exact floor(D*keep); descending abs then ascending coordinate index",
            "ties_elect": "sign of unweighted sum; exact zero elects zero; zero/elected-zero terms excluded from disjoint mean",
            "dare_drop_probability": "1/2",
            "dare_rescale": "divide by 1-p, following paper formula; not modern mergekit L1 restoration",
            "dare_seeds": [5701, 5702, 5703, 5704],
            "dare_selected_seed": 5701,
            "mask_key_format": "lab57-dare-v1|<seed decimal>|<source id>|<coordinate name>",
            "mask_rule": "SHA256 UTF8(key); first eight bytes unsigned big-endian; keep iff value < 2**63. Source IDs included so sources do not intentionally share a mask. This deterministic pseudorandom construction is not itself a proof of IID Bernoulli sampling.",
            "dare_ta_lambda": "1/3",
            "dare_ties_lambda": "1",
            "dare_ties_extra_trim": False,
            "greedy_source_order": "target-validation macro accuracy descending, then source ID ascending; starting source is first; accept proposal iff macro accuracy strictly increases",
            "selection": "Among predeclared 17 named single-model candidates: require retention-validation accuracy >= base accuracy - 1/8; maximize target-validation macro accuracy; tie by predeclared candidate order. CE is reported but never used to break selection ties.",
            "selection_order": ["base", "a", "b", "c", "uniform", "greedy", "ta-1of3", "ta-1of2", "ta-1", "ties-keep1of3-lambda1of2", "ties-keep1of3-lambda1", "ties-keep2of3-lambda1of2", "ties-keep2of3-lambda1", "ties-keep1-lambda1of2", "ties-keep1-lambda1", "dare-ta-seed5701", "dare-ties-seed5701"],
            "heldout_comparison_names": ["base", "a", "b", "c", "uniform", "greedy", "logit-ensemble", "ta-1of3", "ties-keep2of3-lambda1", "dare-ta-seed5701", "dare-ties-seed5701", "validation-selected"],
            "seed_variability_scope": "5702-5704 only describe validation variation and are not selection candidates or additional heldout probes",
        },
        "input_metadata_check": {"source_count": 3, "parameter_count": 9, "rows_per_split": 16, "total_unique_coordinate_pairs": len(all_pairs), "no_forward_or_merge_or_metric_run": True},
    }
    assert len(payload["protocol"]["selection_order"]) == 17
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"status": "design_input_metadata_checked_only", "path": str(OUT.relative_to(ROOT)), "sha256": hashlib.sha256(OUT.read_bytes()).hexdigest(), "base_identity_sha256": base_sha, "pairs": len(all_pairs)}))


if __name__ == "__main__":
    main()
