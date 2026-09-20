"""Run the fixed example once, or inspect saved evidence without any F/B calls."""

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import sys
import traceback


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIG_SHA = "115f40d41ac4e6972663823939d4fc38c72e8a56a93748c2d8eecf4185d4c11b"
SOURCE_PATHS = [f"labs/70-attention-tiles/{name}" for name in
                ("mechanisms.py", "run_lab.py", "config.json")]
DESIGNS = {
    "notes": ("research/reading/training-systems-flash-attention-notes.md",
              "bc9282ab2810d5769a86cee6730b3298e9a7e7b5063a383c77d97f674eb5a9eb"),
    "design": ("research/reading/training-systems-flash-attention-design.md",
               "6085ce11ac7708aa8da5c8215f9463b0dae7c6267167409ae978d5c40c7aa11c"),
    "independent_review": ("research/reading/training-systems-flash-attention-independent-design-review.md",
                           "3518047ce076b7344c008be1661052b4472efc4d5d91ea82e876e7a980e1571e"),
    "execution_design": ("research/reading/training-systems-flash-attention-execution-design.md",
                         "848dc67d560d50ea158f23b3c63758a5b10536abcbf1116aa6559a688494a77e")
}
PLAN = [
    ("dense_base", "dense_forward"),
    ("tiled_bc3", "tiled_forward"),
    ("tiled_bc2", "tiled_forward"),
    ("tiled_reverse", "tiled_forward"),
    ("tiled_masked_value", "tiled_forward"),
    ("tiled_document_zero", "tiled_forward"),
    ("dense_shift", "dense_forward"),
    ("tiled_shift", "tiled_forward"),
    ("backward_jacobian", "jacobian_backward"),
    ("backward_rebuild", "rebuild_backward"),
    ("fd_q_plus", "dense_forward"), ("fd_q_minus", "dense_forward"),
    ("fd_k_plus", "dense_forward"), ("fd_k_minus", "dense_forward"),
    ("fd_v_plus", "dense_forward"), ("fd_v_minus", "dense_forward")
]
FAMILIES = ("dense_forward", "tiled_forward", "jacobian_backward", "rebuild_backward")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identity(path, label):
    return {"path": label, "sha256": digest(path), "bytes": path.stat().st_size}


def read_json(path):
    def bad_constant(value):
        raise ValueError(f"non-standard JSON number {value}")
    return json.loads(path.read_text(encoding="utf-8"), parse_constant=bad_constant)


def write_json(path, value):
    # One report is replaced at stage boundaries; the run directory is never reused.
    text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def finite_tree(value, label="value"):
    if isinstance(value, float):
        require(math.isfinite(value), f"non-finite {label}")
    elif isinstance(value, list):
        for i, item in enumerate(value):
            finite_tree(item, f"{label}[{i}]")
    elif isinstance(value, dict):
        for key, item in value.items():
            finite_tree(item, f"{label}.{key}")


def load_config():
    require(digest(HERE / "config.json") == CONFIG_SHA, "fixed config bytes changed")
    config = read_json(HERE / "config.json")
    require(config["schema"] == "attention-tiles-config-v1", "config schema")
    require(sys.float_info.mant_dig == 53 and sys.float_info.max_exp == 1024,
            "this example requires binary64 Python floats")
    finite_tree(config)
    return config


def source_manifest():
    sources = [identity(ROOT / path, path) for path in SOURCE_PATHS]
    designs = {}
    for name, (path, expected_sha) in DESIGNS.items():
        item = identity(ROOT / path, path)
        require(item["sha256"] == expected_sha, f"fixed design changed: {name}")
        designs[name] = item
    return {"schema": "attention-tiles-sources-v1", "sources": sources, "designs": designs}


def compare(actual, reference, atol, rtol, label):
    """Compare saved scalar/list values only; this never recomputes attention."""
    if isinstance(reference, list):
        require(isinstance(actual, list) and len(actual) == len(reference), f"shape: {label}")
        for i, (a, b) in enumerate(zip(actual, reference)):
            compare(a, b, atol, rtol, f"{label}[{i}]")
    elif reference is None or isinstance(reference, bool):
        require(actual is reference, f"structure: {label}")
    else:
        require(type(actual) in (float, int) and math.isfinite(actual), f"finite scalar: {label}")
        require(math.isfinite(reference), f"finite reference: {label}")
        require(abs(actual - reference) <= atol + rtol * abs(reference), f"difference: {label}")


def linear_loss(output, weights):
    return sum(x * w for row, wr in zip(output, weights) for x, w in zip(row, wr))


def check_saved_values(config, report, checks):
    """Eight mathematical groups, using only already saved arrays and scalar arithmetic."""
    cases = report["cases"]
    base = cases["dense_base"]
    atol, rtol = config["tolerance"]["absolute"], config["tolerance"]["relative"]
    near = lambda a, b, label: compare(a, b, atol, rtol, label)
    finite_tree(cases, "cases")

    allowed = [[j for j in range(7)
                if config["key_valid"][j]
                and config["q_documents"][i] == config["k_documents"][j]
                and config["k_positions"][j] <= config["q_positions"][i]] for i in range(5)]
    require(allowed == config["expected_legal_keys"] == base["legal_keys"], "legal keys")
    expected_valid = [bool(row) for row in allowed]
    require(base["valid_distribution"] == expected_valid, "valid rows")
    checks.append({"name": "legal_relations", "passed": True, "rows": 5})

    for name in ("tiled_bc3", "tiled_bc2"):
        for field in ("output", "lse", "valid_distribution"):
            near(cases[name][field], base[field], f"{name}.{field}")
    checks.append({"name": "forward_two_block_sizes", "passed": True,
                   "output_coordinates_per_path": 10, "valid_lse_per_path": 4})

    for field in ("output", "lse", "valid_distribution"):
        near(cases["tiled_reverse"][field], base[field], f"reverse.{field}")
    transitions = set()
    rescaled_last_row = False
    for name in ("tiled_bc3", "tiled_bc2", "tiled_reverse"):
        for event in cases[name]["events"]:
            transitions.add((event["before"]["valid"], event["block"]["valid"]))
            if event["alpha"] is not None:
                require(0 < event["alpha"] <= 1 and 0 < event["beta"] <= 1, "rescale range")
                if event["query"] == 4 and event["alpha"] < 1:
                    rescaled_last_row = True
    require(transitions == {(False, False), (False, True), (True, False), (True, True)},
            "empty/nonempty merge coverage")
    require(rescaled_last_row, "last-row increasing maximum was not observed")
    checks.append({"name": "reverse_order_and_empty_transitions", "passed": True,
                   "transition_types": 4})

    for i, row in enumerate(base["probabilities"]):
        require(len(row) == 7 and all(p >= 0 for p in row), "probability domain")
        near(sum(row), 1.0 if allowed[i] else 0.0, f"probability sum {i}")
        for j, p in enumerate(row):
            if j not in allowed[i]:
                require(p == 0.0 and base["scores"][i][j] is None, "masked reference entry")
        if allowed[i]:
            for c, out in enumerate(base["output"][i]):
                values = [config["v"][j][c] for j in allowed[i]]
                require(min(values) - atol <= out <= max(values) + atol, "convex value bounds")
        else:
            require(base["output"][i] == [0.0, 0.0] and base["lse"][i] is None, "empty row")
    for name, family in PLAN:
        if family.endswith("forward"):
            require(len(cases[name]["output"]) == 5
                    and all(len(row) == 2 for row in cases[name]["output"]), f"{name} output shape")
            require(len(cases[name]["lse"]) == 5, f"{name} LSE shape")
            require(cases[name]["valid_distribution"] == expected_valid, f"{name} valid flags")
            require(cases[name]["output"][2] == [0.0, 0.0] and cases[name]["lse"][2] is None,
                    f"{name} empty-row convention")
    checks.append({"name": "probabilities_bounds_and_empty_rows", "passed": True})

    near(cases["tiled_masked_value"]["output"], base["output"], "padding value ignored")
    changed = cases["tiled_document_zero"]["output"]
    near(changed[2:], base["output"][2:], "document isolation")
    near(changed[0], [7.0, -3.0], "document perturbation is effective")
    require(changed[0] != base["output"][0], "perturbation did not change target document")
    checks.append({"name": "two_independent_perturbations", "passed": True})

    shift = config["perturbations"]["legal_score_shift"]
    expected_lse = [x + shift if x is not None else None for x in base["lse"]]
    for name in ("dense_shift", "tiled_shift"):
        near(cases[name]["output"], base["output"], f"{name} output")
        near(cases[name]["lse"], expected_lse, f"{name} LSE shifts")
    checks.append({"name": "constant_score_shift", "passed": True, "shift": shift})

    reference = cases["backward_jacobian"]["gradients"]
    rebuilt = cases["backward_rebuild"]["gradients"]
    coordinates = 0
    for name in ("q", "k", "v"):
        near(rebuilt[name], reference[name], f"gradient {name}")
        require(len(reference[name]) == len(config[name]), f"gradient {name} rows")
        for row in reference[name]:
            require(len(row) == 2, "gradient columns")
            coordinates += len(row)
    require(coordinates == config["budget"]["gradient_coordinates"] == 38, "gradient count")
    for gradients in (reference, rebuilt):
        require(gradients["q"][2] == [0.0, 0.0], "empty-query gradient")
        for j in (2, 5):
            require(gradients["k"][j] == gradients["v"][j] == [0.0, 0.0], "unused-key gradient")
    checks.append({"name": "independent_backward_all_coordinates", "passed": True,
                   "coordinates": coordinates})

    fd = config["finite_difference"]
    evidence = []
    for name, i, c in fd["coordinates"]:
        plus = linear_loss(cases[f"fd_{name}_plus"]["output"], config["loss_weights"])
        minus = linear_loss(cases[f"fd_{name}_minus"]["output"], config["loss_weights"])
        value = (plus - minus) / (2 * fd["h"])
        expected = reference[name][i][c]
        # Both comparisons use the same baseline-Jacobian tolerance denominator.
        limit = fd["absolute"] + fd["relative"] * abs(expected)
        require(math.isfinite(value) and abs(value - expected) <= limit, f"FD {name}: Jacobian")
        require(abs(value - rebuilt[name][i][c]) <= limit, f"FD {name}: rebuild")
        evidence.append({"coordinate": [name, i, c], "h": fd["h"],
                         "loss_plus": plus, "loss_minus": minus, "difference": value,
                         "jacobian": expected, "rebuild": rebuilt[name][i][c],
                         "absolute_error": abs(value - expected), "error_limit": limit})
    checks.append({"name": "three_central_differences", "passed": True, "evidence": evidence})


def check_budget(config, report):
    require([(x["name"], x["family"]) for x in report["calls"]] == PLAN, "call order/identity")
    require(set(report["cases"]) == {name for name, _ in PLAN}, "case identities")
    require(set(report["actual"]) == set(FAMILIES), "counter identities")
    for family in FAMILIES:
        records = [x for x in report["calls"] if x["family"] == family]
        require(all(x["status"] == "complete" for x in records), "incomplete call")
        expected = config["budget"][family]
        require(len(records) == expected, f"actual {family}")
        require(report["actual"][family] == {"attempted": expected, "completed": expected},
                f"{family} attempted/completed")
    require(report["no_training"] == {"optimizer_updates": 0, "autograd_calls": 0, "random_draws": 0},
            "no-training identity")
    require(report["planned"] == config["budget"], "planned budget")
    return {"name": "execution_budget", "passed": True, "forward_calls": 14, "backward_calls": 2}


def verify_saved(directory):
    """Read JSON/SHA and compare saved values. Does not load mechanisms.py."""
    directory = directory.resolve()
    config = load_config()
    artifacts = read_json(directory / "artifacts.json")
    require(artifacts["schema"] == "attention-tiles-artifacts-v1", "artifact schema")
    require(set(artifacts["files"]) == {"config.json", "source_manifest.json", "report.json"},
            "artifact file names")
    for name, item in artifacts["files"].items():
        require(identity(directory / name, name) == item, f"saved file identity: {name}")
    require((directory / "config.json").read_bytes() == (HERE / "config.json").read_bytes(),
            "saved config is not the fixed config")
    manifest = read_json(directory / "source_manifest.json")
    require(manifest == source_manifest(), "current source/design identity differs from saved run")
    report = read_json(directory / "report.json")
    require(report["schema"] == "attention-tiles-report-v1" and report["status"] == "complete",
            "only a completed run can pass verification")
    require(report["source_manifest_sha256"] == digest(directory / "source_manifest.json"),
            "report/source binding")
    require(report["config_sha256"] == CONFIG_SHA, "report/config binding")
    require(report["arithmetic"] == config["arithmetic"], "arithmetic identity")
    require(report["float_info"] == {"mant_dig": 53, "max_exp": 1024}, "saved float format")
    finite_tree(report)
    checks = []
    check_saved_values(config, report, checks)
    checks.append({"name": "source_and_config_identity", "passed": True})
    checks.append(check_budget(config, report))
    require(checks == report["checks"], "saved checks do not match saved arrays/counts")
    return {"status": "verified", "numeric_replay": False, "new_forward_calls": 0,
            "new_backward_calls": 0, "checks": len(checks), "report_sha256": digest(directory / "report.json")}


def execute(directory):
    config = load_config()
    manifest = source_manifest()
    directory.mkdir(parents=True, exist_ok=False)  # Refuse any existing output before F/B.
    (directory / "config.json").write_bytes((HERE / "config.json").read_bytes())
    write_json(directory / "source_manifest.json", manifest)
    report = {
        "schema": "attention-tiles-report-v1", "status": "running", "current_stage": "initialised",
        "config_sha256": CONFIG_SHA, "source_manifest_sha256": digest(directory / "source_manifest.json"),
        "arithmetic": config["arithmetic"], "float_info": {"mant_dig": 53, "max_exp": 1024},
        "environment": {"python": sys.version, "implementation": platform.python_implementation(),
                        "platform": platform.platform()},
        "planned": config["budget"],
        "actual": {name: {"attempted": 0, "completed": 0} for name in FAMILIES},
        "no_training": {"optimizer_updates": 0, "autograd_calls": 0, "random_draws": 0},
        "calls": [], "cases": {}, "checks": [], "failure": None
    }
    save = lambda: write_json(directory / "report.json", report)
    save()
    try:
        # Trusted repository source only, never source copied into a result directory.
        spec = importlib.util.spec_from_file_location("attention_tiles_mechanisms", HERE / "mechanisms.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        def call(name, family, function, *args, **kwargs):
            require((name, family) == PLAN[len(report["calls"])], "unexpected numerical call")
            stats = module.new_stats()
            record = {"name": name, "family": family, "status": "attempted", "stats": stats}
            report["current_stage"] = name
            report["calls"].append(record)
            report["actual"][family]["attempted"] += 1
            save()
            try:
                result = function(*args, stats=stats, **kwargs)
            except Exception:
                record["status"] = "failed"
                raise
            # Completed counts mean the function returned; later evidence validation can still fail.
            report["actual"][family]["completed"] += 1
            record["status"] = "complete"
            finite_tree(result, name)
            report["cases"][name] = result
            save()
            return result

        base = call("dense_base", "dense_forward", module.dense_forward, config)
        tiled = call("tiled_bc3", "tiled_forward", module.tiled_forward, config, key_block=3)
        call("tiled_bc2", "tiled_forward", module.tiled_forward, config, key_block=2)
        call("tiled_reverse", "tiled_forward", module.tiled_forward, config, key_block=3, reverse=True)

        changed = copy.deepcopy(config)
        change = config["perturbations"]["masked_value"]
        changed["v"][change["v_index"]] = change["v_value"][:]
        call("tiled_masked_value", "tiled_forward", module.tiled_forward, changed, key_block=3)
        changed = copy.deepcopy(config)  # A separate perturbation, not cumulative.
        change = config["perturbations"]["document_zero"]
        changed["k"][change["index"]] = change["k_value"][:]
        changed["v"][change["index"]] = change["v_value"][:]
        call("tiled_document_zero", "tiled_forward", module.tiled_forward, changed, key_block=3)

        shift = config["perturbations"]["legal_score_shift"]
        call("dense_shift", "dense_forward", module.dense_forward, config, shift=shift)
        call("tiled_shift", "tiled_forward", module.tiled_forward, config, key_block=3, shift=shift)
        call("backward_jacobian", "jacobian_backward", module.jacobian_backward, config, dense_cache=base)
        call("backward_rebuild", "rebuild_backward", module.rebuild_backward, config,
             tiled_cache=tiled, key_block=3)

        for name, i, c in config["finite_difference"]["coordinates"]:
            for suffix, sign in (("plus", 1), ("minus", -1)):
                changed = copy.deepcopy(config)
                changed[name][i][c] += sign * config["finite_difference"]["h"]
                call(f"fd_{name}_{suffix}", "dense_forward", module.dense_forward, changed)

        report["current_stage"] = "check_saved_values"
        save()
        check_saved_values(config, report, report["checks"])
        require(manifest == source_manifest(), "source/design changed during run")
        report["checks"].append({"name": "source_and_config_identity", "passed": True})
        report["checks"].append(check_budget(config, report))
        report["status"], report["current_stage"] = "complete", "complete"
        save()
        write_json(directory / "artifacts.json", {
            "schema": "attention-tiles-artifacts-v1",
            "files": {name: identity(directory / name, name) for name in
                      ("config.json", "source_manifest.json", "report.json")}
        })
    except Exception as error:
        report["status"] = "failed"
        report["failure"] = {"type": type(error).__name__, "message": str(error),
                             "traceback": traceback.format_exc()}
        save()  # Best effort for ordinary exceptions; disk failure/forced kill is not covered.
        raise
    return {"status": "complete", "output": str(directory), "forward_calls": 14,
            "backward_calls": 2, "checks": len(report["checks"])}


def main():
    if not __debug__:
        raise SystemExit("Run without -O: this teaching entry point does not support optimised mode.")
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path, help="new result directory; existing directory is refused")
    action.add_argument("--verify", type=Path, help="read existing JSON/SHA only; no new attention calls")
    args = parser.parse_args()
    if args.verify is not None:
        result = verify_saved(args.verify)
    else:
        result = execute(args.output.resolve())
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
