"""Independent small arithmetic examples; never imports or runs mergekit/PEFT."""
from __future__ import annotations

import argparse
import ast
from fractions import Fraction as F
import hashlib
import itertools
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "9eeb539892c6753b032ea164e818b44a8c7a401b"
SOURCE = ROOT / ".references/mergekit-engineering/source" / COMMIT


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    out = Path(args.out)
    if out.exists():
        raise FileExistsError(out)
    identities = []
    for name in ("source", "supplement"):
        manifest = ROOT / f"research/manifests/mergekit-engineering-{name}.json"
        for entry in json.loads(manifest.read_text(encoding="utf-8"))["files"]:
            content = (ROOT / entry["path"]).read_bytes()
            assert hashlib.sha256(content).hexdigest() == entry["sha256"], entry["path"]
            identities.append({"path": entry["path"], "sha256": entry["sha256"]})

    # This AST block checks recorded literal defaults only, not runtime semantics.
    registry = ast.parse((SOURCE / "mergekit/merge_methods/registry.py").read_text())
    defaults = {}
    for node in ast.walk(registry):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "GeneralizedTaskArithmeticMerge":
            values = {k.arg: ast.literal_eval(k.value) for k in node.keywords if k.arg in ("method_name", "default_normalize", "default_rescale")}
            defaults[values.pop("method_name")] = values
    assert defaults["ties"] == {"default_normalize": True, "default_rescale": False}
    assert defaults["dare_ties"] == defaults["dare_linear"] == {"default_normalize": False, "default_rescale": True}
    assert defaults["task_arithmetic"] == {"default_normalize": False, "default_rescale": False}

    rows = []
    def record(name, values):
        rows.append({"name": name, "status": "passed", "values": values})

    # Exhaust all masks rather than reusing a random seed or calling upstream.
    delta = (F(1), F(3))
    mask_rows, means_l1, means_inverse = [], [F(0), F(0)], [F(0), F(0)]
    for mask in itertools.product((0, 1), repeat=2):
        masked = [x * m for x, m in zip(delta, mask)]
        total = sum(abs(x) for x in masked)
        restored = [x * sum(delta) / total for x in masked] if total else masked
        inverse = [x * 2 for x in masked]
        means_l1 = [a + b / 4 for a, b in zip(means_l1, restored)]
        means_inverse = [a + b / 4 for a, b in zip(means_inverse, inverse)]
        mask_rows.append({"mask": mask, "l1": list(map(str, restored)), "inverse_keep_probability": list(map(str, inverse))})
    assert means_l1 == [F(5, 4), F(7, 4)]
    assert means_inverse == list(delta)
    record("enumerated_random_L1_rescaling_is_not_coordinate_unbiased", {"delta": [1, 3], "keep_probability": "1/2", "outcomes": mask_rows, "mean_l1": list(map(str, means_l1)), "mean_inverse": list(map(str, means_inverse)), "all_dropped_probability": "1/4"})

    # The same retained fraction means different selected coordinates at tensor boundaries.
    tensor_a, tensor_b = [F(1, 10), F(2, 10)], [F(10), F(20)]
    per_tensor = [0, tensor_a[1], 0, tensor_b[1]]
    whole_model = [0, 0, tensor_b[0], tensor_b[1]]
    assert per_tensor != whole_model and int(F(1, 2) * 1) == 0
    record("per_tensor_topk_differs_from_global_topk", {"per_tensor": list(map(str, per_tensor)), "global": list(map(str, whole_model)), "one_element_tensor_k_at_density_half": 0})

    # One coordinate, nonuniform positive weights. Vote takes place after weighting.
    raw = [F(3), F(-2)]
    weights = [F(1), F(2)]
    weighted = [a*b for a, b in zip(raw, weights)]
    sign = 1 if sum(weighted) >= 0 else -1
    accepted = [i for i, x in enumerate(weighted) if (1 if x > 0 else -1 if x < 0 else 0) == sign]
    numerator = sum(weighted[i] for i in accepted)
    denominator = sum(weights[i] for i in accepted)
    assert sum(raw) > 0 and sign == -1 and numerator == -4 and numerator / denominator == -2
    record("weighted_consensus_and_normalization", {"raw": [3, -2], "weights": [1, 2], "weighted": [3, -4], "elected_sign": sign, "normalized_delta": -2, "unnormalized_delta": -4})

    values = [F(1), F(-1), F(0)]
    elected = 1 if sum(values) >= 0 else -1
    accepted = [int((1 if x > 0 else -1 if x < 0 else 0) == elected) for x in values]
    assert accepted == [1, 0, 0]
    record("zero_sum_vote_selects_positive_and_excludes_zero", {"deltas": [1, -1, 0], "accepted": accepted})

    base, children = F(10), [F(12), F(14)]
    summed = base + sum(c-base for c in children)
    averaged = base + sum(c-base for c in children) / len(children)
    assert summed == 16 and averaged == 13
    record("normalize_changes_delta_scale", {"base": 10, "children": [12, 14], "sum_result": 16, "normalized_result": 13})

    # Two models have identical token semantics but opposite row order.
    a_vocab, b_vocab = {"cat": 0, "dog": 1}, {"cat": 1, "dog": 0}
    a_rows, b_rows = [F(2), F(-2)], [F(-2), F(2)]
    aligned_b = [b_rows[b_vocab[t]] for t in a_vocab]
    naive = [(a+b)/2 for a,b in zip(a_rows,b_rows)]
    correct = [(a+b)/2 for a,b in zip(a_rows,aligned_b)]
    assert correct == a_rows and naive == [0, 0]
    record("token_string_alignment_matters_for_embedding_and_output_rows", {"naive": list(map(str, naive)), "aligned": list(map(str, correct)), "scope": "scalar row example; not tokenizer pipeline equivalence"})

    forced_rows, weights = [F(3), F(3)], [F(1), F(1)]
    final = sum(x*w for x,w in zip(forced_rows,weights))
    assert final == 6 and final != forced_rows[0]
    record("force_premerge_rows_does_not_make_unnormalized_linear_idempotent", {"forced_row_in_both_inputs": 3, "final_with_weights_1_1_normalize_false": 6})

    # Gauge-equivalent rank-one factors: both deltas are 1; averaged factors cancel.
    a1, b1, a2, b2 = F(1), F(1), F(-1), F(-1)
    true_delta = (b1*a1+b2*a2)/2
    naive_delta = ((b1+b2)/2)*((a1+a2)/2)
    assert true_delta == 1 and naive_delta == 0
    record("averaging_LoRA_factors_is_not_averaging_delta_weights", {"delta_average": 1, "averaged_factors_product": 0, "scope": "not a claim about PEFT internal weighted-adapter implementation"})

    # Toy integer-grid rounder: quantization is nonlinear, not a backend simulation.
    b, d = F(49,100), F(49,100)
    after = round(b+d)
    before = F(round(b))+d
    assert after == 1 and before == F(49,100) and round(before) == 0
    record("quantization_order_is_not_interchangeable", {"round_after_sum": 1, "round_base_then_add": "49/100", "round_again": 0, "scope": "unit-grid scalar counterexample, no packed-int4/8 implementation"})

    half = lambda x: struct.unpack("e", struct.pack("e", x))[0]
    assert half(1.0001) == half(1.0) == 1.0
    record("wider_output_cannot_restore_already_rounded_input_delta", {"stored_fp16_base": half(1.0), "stored_fp16_child": half(1.0001), "fp64_subtraction_after_load": float(half(1.0001))-float(half(1.0)), "scope": "IEEE half using Python struct, not mergekit backend execution"})

    byte_limit = 5_000_000_000
    assert 5_000_000_000 * 2 == 10_000_000_000
    record("shard_size_unit_is_bytes_not_parameter_count", {"source_default_byte_limit": byte_limit, "fp16_values_in_5GB_ignoring_headers": byte_limit//2, "bytes_for_5B_fp16_values": 10_000_000_000, "scope": "arithmetic; no huge tensors allocated"})

    payload = {"schema": 1, "status": "passed", "commit": COMMIT, "source_identities_verified": identities, "literal_defaults_only": defaults, "mechanism_check_count": len(rows), "checks": rows, "limits": ["Only standard-library arithmetic and source identity/default inspection executed.", "No upstream import, merge, model loading, adapter materialization, inference, benchmark, or quantization backend executed.", "AST literals are not a semantic proof. Arithmetic examples validate the explicitly stated formula and counterexample, not all upstream paths."]}
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "checks": len(rows), "sources": len(identities), "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    main()
