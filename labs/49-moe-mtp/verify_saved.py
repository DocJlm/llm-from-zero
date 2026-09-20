"""Independent stdlib-only recomputation of a saved report and all parameter gradients."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import scalar_oracle as oracle

HERE = Path(__file__).resolve().parent


def close(value, target, tolerance=1e-10, name="value"):
    error = oracle.max_error(value, target)
    if error > tolerance:
        raise AssertionError(f"{name}: error={error} > {tolerance}")
    return error


def verify(path):
    r = json.loads(Path(path).read_text(encoding="utf8"))
    config = json.loads((HERE / "config.json").read_text(encoding="utf8"))
    assert r["config"] == config
    for name, digest in r["sources"].items():
        assert Path(name).name == name, name
        assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest, name
    moe_max, moe_coordinates = 0.0, 0
    parameters = r["moe"]["parameters"]
    assert r["moe"]["parameter_count_excluding_input"] == 112
    for name, case in r["moe"]["cases"].items():
        kwargs = {key: case[key] for key in ("k", "normalize", "capacity")}
        scalar = oracle.moe_forward(parameters, **kwargs)
        close(case["output"], scalar, name=name)
        close(case["loss"], oracle.moe_loss(parameters, **kwargs), name=name + ".loss")
        region = oracle.moe_region_signature(parameters, kwargs["k"])
        def evaluate(q):
            assert oracle.moe_region_signature(q, kwargs["k"]) == region
            return oracle.moe_loss(q, **kwargs)
        for key, values in parameters.items():
            close(case["gradients"][key], case["dense_gradients"][key], name=name + key)
            for indices, _ in oracle.leaves(values):
                fd = oracle.finite_difference(parameters, key, indices, evaluate, 1e-5)
                error = close(fd, oracle.access(case["gradients"][key], indices), 2e-8, name + key + str(indices))
                moe_max = max(moe_max, error)
                moe_coordinates += 1
    assert r["moe"]["cases"]["top1_capacity2"]["route"]["dropped_rows"] == [2]
    assert r["moe"]["cases"]["top1_capacity2"]["route"]["load_after_capacity"] == [2, 2, 1, 0]
    assert r["moe"]["top1_gate_comparison"]["raw_router_gradient_max"] > 1e-4
    assert r["moe"]["top1_gate_comparison"]["normalized_router_gradient_max"] < 1e-12
    probabilities = [oracle.softmax(oracle.mv(row, parameters["router"])) for row in parameters["x"]]
    def scalar_auxiliary(rows):
        experts = len(rows[0])
        winners = [max(range(experts), key=lambda e: row[e]) for row in rows]
        fraction = [winners.count(e) / len(rows) for e in range(experts)]
        mean = [math.fsum(row[e] for row in rows) / len(rows) for e in range(experts)]
        return config["moe"]["auxiliary_alpha"] * experts * math.fsum(f*p for f,p in zip(fraction,mean))
    aux = r["moe"]["auxiliary"]
    assert aux["alpha"] == config["moe"]["auxiliary_alpha"]
    close(aux["whole_group_loss"], scalar_auxiliary(probabilities), name="configured whole auxiliary")
    close(aux["mean_of_two_group_losses"], (scalar_auxiliary(probabilities[:3]) + scalar_auxiliary(probabilities[3:])) / 2,
          name="configured grouped auxiliary")
    mtp_results = {}
    tokens, documents = config["mtp"]["tokens"], config["mtp"]["documents"]
    labels, counts = oracle.label_table(tokens, documents, config["mtp"]["prediction_heads"])
    assert counts == [7, 4, 1]
    for mode, case in r["mtp"].items():
        parameters = case["parameters"]
        assert case["parameter_count"] == (544 if mode == "parallel" else 504)
        assert sum(1 for value in parameters.values() for _ in oracle.leaves(value)) == case["parameter_count"]
        scalar = oracle.mtp_forward(parameters, tokens, documents, config, mode)
        close(case["logits"], scalar, name=mode + ".logits")
        sums, n = oracle.mtp_components(scalar, tokens, documents, config["mtp"]["prediction_heads"])
        assert labels == case["labels"] and n == case["counts"] == counts
        close(case["loss_sums"], sums)
        close(case["loss"], oracle.mtp_loss(parameters, tokens, documents, config, mode))
        maximum = 0.0
        coordinate_count = 0
        for key, value in parameters.items():
            for other in ("per_head_summed_gradients", "independent_document_gradients", "microbatch_gradients"):
                close(case["gradients"][key], case[other][key], name=mode + other + key)
            if mode == "parallel":
                close(case["gradients"][key], case["serial"]["gradients"][key], name="serial" + key)
            for indices, _ in oracle.leaves(value):
                fd = oracle.finite_difference(parameters, key, indices,
                    lambda q: oracle.mtp_loss(q, tokens, documents, config, mode), 1e-5)
                error = close(fd, oracle.access(case["gradients"][key], indices), 4e-8, mode + key + str(indices))
                maximum = max(maximum, error)
                coordinate_count += 1
        assert case["checks"]["wrong_microbatch_mean_gradient_error"] > 0.01
        assert case["checks"]["lambda_zero_base_gradient_error"] < 1e-12
        assert case["dependencies"]["forbidden_max_abs"] == 0.0
        if mode == "parallel":
            assert case["serial"]["wrong_clear_unembedding_gradient_error"] > 0.01
        else:
            assert case["dependencies"]["allowed_teacher_future_max_abs"] > 1e-3
        mtp_results[mode] = {"independent_finite_difference_coordinates": coordinate_count, "maximum_error": maximum}
    joint = [[Fraction(21, 100), Fraction(39, 100)], [Fraction(39, 100), Fraction(1, 100)]]
    assert sum(joint[0]) == sum(row[0] for row in joint) == Fraction(3, 5)
    assert joint[0][1] / sum(joint[0]) == Fraction(13, 20)
    assert r["draft_counterexample"]["independent_argmax"] == "AA"
    assert r["draft_counterexample"]["autoregressive_greedy"] == "AB"
    return {"status": "passed", "source_files": len(r["sources"]), "moe_coordinates": moe_coordinates,
            "moe_difference_max_error": moe_max, "mtp": mtp_results,
            "configured_auxiliary_values_checked": True,
            "scope": "stdlib-only per-document/per-expert forward and central difference of every saved parameter coordinate; configured whole/grouped auxiliary values and stored cross-path gradients checked; Jacobian zero flags are reported by Torch run and separately exercised in check_examples"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", nargs="?", type=Path, default=HERE / "runs/cpu-fixed-v2/report.json")
    args = parser.parse_args()
    print(json.dumps(verify(args.report), ensure_ascii=False, indent=2))
