"""Verify identities/schema and independently replay the saved arithmetic (stdlib only)."""
from pathlib import Path
from copy import deepcopy
import argparse
import hashlib
import json
import math
import random
import re
import oracle

HERE = Path(__file__).resolve().parent
SOURCE_FILES = ("fixture.json", "mechanisms.py", "oracle.py", "checks.py", "run.py", "verify_saved.py", "report-contract.json", "README.md", "requirements.txt")
BASE_KEYS = {"schema_version", "status", "configuration", "checks", "training", "jacobians", "microbatch", "cart", "exact_oracles", "mask_count_network", "trajectories", "secondary", "provenance"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def match(actual, expected, atol=2e-13, path="root"):
    if isinstance(expected, dict):
        require(isinstance(actual, dict) and set(actual) == set(expected), path + " dictionary schema")
        return max((match(actual[k], expected[k], atol, path + "." + k) for k in expected), default=0.0)
    if isinstance(expected, list):
        require(isinstance(actual, list) and len(actual) == len(expected), path + " list shape")
        return max((match(a, b, atol, path + f"[{i}]") for i, (a, b) in enumerate(zip(actual, expected))), default=0.0)
    if isinstance(expected, float):
        require(type(actual) is float and math.isfinite(actual) and math.isfinite(expected) and abs(actual - expected) <= atol, path + " numeric mismatch")
        return abs(actual - expected)
    require(type(actual) is type(expected) and actual == expected, path + " value/type mismatch")
    return 0.0


def digest(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def secondary_fixture(f):
    c = f["secondary"]
    result = {"shape": {k: c[k] for k in ("B", "T", "d", "dk", "dv")}}
    d, dk, dv = c["d"], c["dk"], c["dv"]
    shape_map = {"E": [8, d], "P": [8, d], "Wq": [d, dk], "Wk": [d, dk], "Wv": [d, dv], "Wo": [dv, d], "Wlm": [d, 5], "b": [5]}
    rng = random.Random(c["seed"])
    result["parameters"] = {n: {"shape": sh, "values_row_major": [rng.uniform(-.2, .2) for _ in range(math.prod(sh))]} for n, sh in shape_map.items()}
    result["training"] = {n: deepcopy(c[n]) for n in ("clean_ids", "doc_ids", "position_ids", "target_eligible", "selected_mask", "doc_t")}
    result["training"].update(valid=[[True] * c["T"]], delta=[[[0.0] * d for _ in range(c["T"])]])
    return result


def training_values(f, records, combinations, check_fd):
    require(len(records) == len(combinations), "training case count")
    maximum = 0.0
    for record, (mode, reduction) in zip(records, combinations):
        require(set(record) == {"mode", "reduction", "values", "forward_max_error", "gradients", "finite_difference_max_error", "finite_difference_coordinates"}, "training record schema")
        match(record["mode"], mode)
        match(record["reduction"], reduction)
        expected = oracle.evaluate(f, mode=mode, reduction=reduction)
        error = match(record["values"], expected)
        match(record["forward_max_error"], error, 0)
        if check_fd and reduction in ("fixed_token", "response_mean"):
            finite = oracle.finite_differences(f, mode, reduction, f["gradient"]["finite_difference_step"])
            error = match(record["gradients"], finite, f["gradient"]["atol"])
            match(record["finite_difference_coordinates"], sum(map(len, finite.values())))
            match(record["finite_difference_max_error"], error, 0)
            maximum = max(maximum, error)
        else:
            match(record["gradients"], None)
            match(record["finite_difference_coordinates"], 0)
            match(record["finite_difference_max_error"], None)
    return maximum


def verify_payload(report, fixture):
    """Pure validation/replay entry point, also usable for in-memory tamper checks."""
    require(isinstance(report, dict) and set(report) == BASE_KEYS, "top-level report schema")
    contract = json.loads((HERE / "report-contract.json").read_text(encoding="utf-8"))
    match(report["schema_version"], 1)
    match(report["status"], "mechanisms_checked_no_training")
    match(report["configuration"], contract["configuration"], 0)
    match(report["checks"], contract["check_names"], 0)
    provenance = report["provenance"]
    require(isinstance(provenance, dict) and set(provenance) == {"python", "torch", "execution", "check_seconds", "sources"}, "provenance schema")
    require(type(provenance["python"]) is str and re.fullmatch(r"3\.\d+\.\d+", provenance["python"]) is not None, "python version")
    match(provenance["torch"], "2.8.0+cpu")
    match(provenance["execution"], "CPU float64; no training")
    require(type(provenance["check_seconds"]) is float and math.isfinite(provenance["check_seconds"]) and provenance["check_seconds"] >= 0, "recorded duration")
    match(provenance["sources"], {n: digest((HERE / n).read_bytes()) for n in SOURCE_FILES}, 0)
    match(fixture, json.loads((HERE / "fixture.json").read_text(encoding="utf-8")), 0)
    modes = ("same_position", "previous_in_document")
    reductions = ("fixed_token", "response_mean", "random_mask", "cart")
    grad_max = training_values(fixture, report["training"], [(a, b) for a in modes for b in reductions], True)
    # Full saved input Jacobians are checked against independent scalar differences.
    cfg = fixture["training"]
    targets = [[r, i] for r, row in enumerate(cfg["clean_ids"]) for i in range(len(row)) if cfg["target_eligible"][r][i]]
    require(len(report["jacobians"]) == 4, "jacobian count")
    jac_max = 0.0
    for rec, (mode, vis) in zip(report["jacobians"], [(a, b) for a in modes for b in ("bidirectional", "causal_control")]):
        require(set(rec) == {"mode", "visibility", "targets", "shape", "jacobian", "forbidden_coordinates", "forbidden_max_abs", "visible_right_max_abs"}, "jacobian schema")
        match(rec["mode"], mode)
        match(rec["visibility"], vis)
        match(rec["targets"], targets)
        match(rec["shape"], [7, 5, 2, 8, 3])
        fd = oracle.jacobian_finite_difference(fixture, mode, vis)
        jac_max = max(jac_max, match(rec["jacobian"], fd, 2e-8))
        forbidden, right = 0, 0.0
        for a, (r, i) in enumerate(targets):
            source = i if mode == "same_position" else i - 1
            for rr in range(2):
                for j in range(8):
                    forbidden_path = rr != r or not cfg["valid"][rr][j] or cfg["doc_ids"][rr][j] != cfg["doc_ids"][r][i] or (vis == "causal_control" and j > source)
                    values = [rec["jacobian"][a][v][rr][j][k] for v in range(5) for k in range(3)]
                    if forbidden_path:
                        forbidden += 15
                        require(all(v == 0.0 for v in values), "forbidden jacobian path")
                    if rr == r and cfg["valid"][rr][j] and cfg["doc_ids"][rr][j] == cfg["doc_ids"][r][i] and j > source and not cfg["selected_mask"][rr][j]:
                        right = max(right, max(map(abs, values)))
        match(rec["forbidden_coordinates"], forbidden)
        match(rec["forbidden_max_abs"], 0.0, 0)
        match(rec["visible_right_max_abs"], right, 0)
        require(right > 1e-9 if vis == "bidirectional" else right == 0, "right-context witness")
    require(len(report["microbatch"]) == 2, "microbatch count")
    for rec, mode in zip(report["microbatch"], modes):
        require(set(rec) == {"mode", "global_weight_gradient_errors", "naive_microbatch_loss", "fixed_token_loss", "naive_minus_fixed"}, "microbatch schema")
        match(rec["mode"], mode)
        require(set(rec["global_weight_gradient_errors"]) == {"fixed_token", "response_mean"}, "microbatch gradient fields")
        require(all(type(v) is float and math.isfinite(v) and 0 <= v <= 2e-13 for v in rec["global_weight_gradient_errors"].values()), "microbatch gradient bounds")
        calc = oracle.evaluate(fixture, mode=mode)
        sums = [sum(calc["ce"][r][i] / cfg["doc_t"][str(doc)] for i, group in enumerate(cfg["doc_ids"][r]) if group == doc) for r, doc in ((0, 10), (0, 11), (1, 20))]
        naive = ((sums[0] + sums[1]) / 4 + sums[2] / 3) / 2
        match(rec["naive_microbatch_loss"], naive)
        match(rec["fixed_token_loss"], calc["loss"])
        match(rec["naive_minus_fixed"], naive - calc["loss"])
        require(abs(rec["naive_minus_fixed"]) > 1e-7, "microbatch counterexample")
    noisy = [[5 if cfg["selected_mask"][r][i] else v for i, v in enumerate(row)] for r, row in enumerate(cfg["clean_ids"])]
    expected_cart = {"six_position": [.13645, .1355, .13145], "packed": [
        {"p": p, "weights": oracle.scalar_cart(noisy, cfg["doc_ids"], cfg["valid"], cfg["position_ids"], cfg["selected_mask"], p)} for p in (.1, 1.0)]}
    match(report["cart"], expected_cart)
    match(report["exact_oracles"], oracle.exact_oracles(), 0)
    match(report["mask_count_network"], oracle.count_network_expectation(fixture))
    recipes = [(mode, policy, schedule, False) for mode in modes for schedule in ("quotient_remainder", "dream_floor") for policy in ("confidence", "random_priority")]
    # Saved order is eight quota paths interleaved with each mode's Bernoulli path.
    recipes = [(mode, policy, schedule, False) for mode in modes for policy, schedule in [("confidence", "quotient_remainder"), ("random_priority", "quotient_remainder"), ("confidence", "dream_floor"), ("random_priority", "dream_floor"), ("random_priority", "bernoulli")]]
    recipes.append(("same_position", "confidence", "quotient_remainder", True))
    require(len(report["trajectories"]) == len(recipes), "trajectory count")
    for record, recipe in zip(report["trajectories"], recipes):
        match(record, oracle.replay_decode(fixture, *recipe))
    sec = secondary_fixture(fixture)
    require(set(report["secondary"]) == {"fixture", "cases"}, "secondary schema")
    match(report["secondary"]["fixture"], sec, 0)
    training_values(sec, report["secondary"]["cases"], [(a, "fixed_token") for a in modes], False)
    return {"status": "independent_saved_replay_passed", "checks_recorded": len(report["checks"]),
            "gradient_coordinates": 584, "gradient_max_error": grad_max, "jacobian_max_error": jac_max,
            "trajectories_replayed": 11}


def verify_directory(directory):
    directory = Path(directory).resolve()
    require(directory.is_dir(), "run directory")
    require({p.name for p in directory.iterdir()} == {"fixture.json", "report.json", "sha256.json"}, "run file inventory")
    index = json.loads((directory / "sha256.json").read_text(encoding="utf-8"))
    match(index, {"schema_version": 1, "files": {n: digest((directory / n).read_bytes()) for n in ("fixture.json", "report.json")}}, 0)
    require((directory / "fixture.json").read_bytes() == (HERE / "fixture.json").read_bytes(), "fixture byte identity")
    return verify_payload(json.loads((directory / "report.json").read_text(encoding="utf-8")), json.loads((directory / "fixture.json").read_text(encoding="utf-8")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify_directory(args.directory), ensure_ascii=False))
