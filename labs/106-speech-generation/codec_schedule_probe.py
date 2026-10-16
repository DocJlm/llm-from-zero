"""Run the frozen A2 specification once into a new repository output directory."""
import argparse
import copy
import hashlib
import json
import math
import platform
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from codec_schedule import (
    schedule, restore, missing_coordinates, dependency_mask, embedding_sums,
    batch_tables, masked_ce, grouped_loss, merge_streams, nominal_rate,
)

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def clean(value):
    if isinstance(value, np.ndarray):
        return clean(value.tolist())
    if isinstance(value, np.generic):
        return clean(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return "NaN" if math.isnan(value) else "Infinity" if value > 0 else "-Infinity"
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


def near(actual, expected, atol=1e-12):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=atol)


def numeric_grid(rows, shape):
    """Lossless with the accompanying valid mask; -1 is not a codec ID."""
    return np.array([[v if v is not None else -1 for v in row] for row in rows],
                    dtype=np.int64).reshape(shape)


def run(output):
    output = output.resolve()
    if not output.is_relative_to(ROOT) or output.exists():
        raise ValueError("Choose a new output directory inside this repository")
    receipt_path = ROOT / "research/speech-generation-codec-schedule-spec-acceptance-v1.json"
    receipt = json.loads(receipt_path.read_text("utf-8"))
    required = {"labs/106-speech-generation/CODEC_SCHEDULE_SPEC_V1.md",
                "labs/106-speech-generation/codec-schedule-inputs-v1.json"}
    frozen = receipt["files"]
    if (len(frozen) != 2 or {item["path"] for item in frozen} != required
            or any(identity(ROOT / item["path"]) != item for item in frozen)):
        raise ValueError("Preexecution specification/input differs from the frozen receipt")
    input_path = HERE / "codec-schedule-inputs-v1.json"
    inputs = json.loads(input_path.read_text("utf-8"))
    if inputs["actual_results"] is not None:
        raise ValueError("Frozen authored inputs must not contain runtime results")
    torch.set_num_threads(1)
    output.mkdir(parents=True, exist_ok=False)
    (output / "authored-inputs.json").write_bytes(input_path.read_bytes())
    checks, arrays = [], {}
    A, K, V = inputs["primary"], inputs["codebooks"], inputs["cardinality"]
    patterns = inputs["patterns"]

    def check(name, expectation, function):
        record = {"id": name, "expected": expectation, "passed": False, "observed": {}}
        checks.append(record)
        try:
            function(record["observed"])
            record["passed"] = True
        except Exception as exc:
            record.update(error=repr(exc), traceback=traceback.format_exc())

    def h01(out):
        out["cases"] = []
        for case in inputs["rate_cases"]:
            actual = nominal_rate(case["duration_s"], case["frame_rate_hz"],
                                  case["codebooks"], case["cardinality"])
            out["cases"].append({"input": case, "actual": actual})
            assert actual["frames"] == case["expected_frames"]
            assert actual["indices"] == case["expected_indices"]
            assert actual["nominal_bits"] == case["expected_nominal_bits"]
        out["measurement"] = "nominal metadata arithmetic, not bytes or elapsed time"
    check("H01", "125/1000/11000 and 750/6000/60000 frames/IDs/bits", h01)

    def pattern_check(pattern, out):
        d = pattern["delays"]
        actual = schedule(A, d, K, V)
        out["schedule"] = actual
        out["inverse"] = restore(actual["grid"], len(A), d, K, V)
        out["missing_after_T"] = missing_coordinates(len(A), d, K, V, len(A))
        out["missing_after_full"] = missing_coordinates(len(A), d, K, V, actual["rows"])
        assert actual["grid"] == pattern["expected_grid"]
        assert actual["valid"].sum(axis=1).tolist() == pattern["expected_valid_per_row"]
        assert actual["valid_count"] == 12
        assert actual["ready_rows"] == pattern["expected_ready_rows"]
        assert actual["nominal_ready_ms"] == pattern["expected_ready_ms"]
        assert out["missing_after_T"] == pattern["expected_missing_if_stopped_at_T"]
        assert out["inverse"] == A and out["missing_after_full"] == []
        shape = (actual["rows"], K)
        prefix = pattern["id"]
        arrays[prefix + "_grid"] = numeric_grid(actual["grid"], shape)
        arrays[prefix + "_source_t"] = numeric_grid(actual["source_t"], shape)
        arrays[prefix + "_source_q"] = numeric_grid(actual["source_q"], shape)
        arrays[prefix + "_valid"] = actual["valid"]
        arrays[prefix + "_inverse"] = np.array(out["inverse"], dtype=np.int64)
        if prefix == "one":
            # These additional inverse contract cases are separate from H13's 21.
            bad_padding = copy.deepcopy(actual["grid"])
            bad_padding[0][1] = 0
            cases = [("extra_digit_in_padding", bad_padding),
                     ("short_grid", actual["grid"][:-1]),
                     ("short_row", [row[:-1] for row in actual["grid"]])]
            out["additional_inverse_contract_checks"] = []
            for name, grid in cases:
                item = {"name": name, "grid": grid}
                out["additional_inverse_contract_checks"].append(item)
                try:
                    restore(grid, len(A), d, K, V)
                except ValueError as exc:
                    item.update(rejected=True, exception_type=type(exc).__name__, message=str(exc))
                else:
                    raise AssertionError("inverse accepted " + name)

    for index, pattern in enumerate(patterns, start=2):
        check(f"H{index:02d}", pattern,
              lambda out, p=pattern: pattern_check(p, out))

    def h05(out):
        out["histories"] = []
        t, q = inputs["query_source_coordinate"]
        for pattern in patterns:
            d = pattern["delays"]
            result = schedule(A, d, K, V)
            mask = dependency_mask(result["valid"])
            rank = (t + d[q]) * K + q
            history = []
            for source in np.flatnonzero(mask[rank]):
                s, j = divmod(int(source), K)
                history.append([result["source_t"][s][j], result["source_q"][s][j]])
            out["histories"].append({"pattern": pattern["id"], "target_rank": rank,
                                     "history": history})
            assert history == pattern["expected_query_history"]
        assert len({json.dumps(item["history"]) for item in out["histories"]}) == 3
    check("H05", "three distinct predeclared histories for A[1,1]", h05)

    def h06(out):
        out["patterns"] = []
        for pattern in patterns:
            d = pattern["delays"]
            result = schedule(A, d, K, V)
            mask = dependency_mask(result["valid"])
            # Independent oracle enumerates physical cells, then sorts by their
            # scheduled rank. It does not reuse the implementation's lower triangle.
            ordered = sorted([(t, q) for t in range(len(A)) for q in range(K)],
                             key=lambda pair: (pair[0] + d[pair[1]]) * K + pair[1])
            ranks = [(t + d[q]) * K + q for t, q in ordered]
            oracle = np.zeros(mask.shape, dtype=bool)
            histories = []
            for i, ((t, q), rank) in enumerate(zip(ordered, ranks)):
                oracle[rank, ranks[:i]] = True
                histories.append({"target_source": [t, q], "target_rank": rank,
                                  "source_history": ordered[:i]})
            np.testing.assert_array_equal(mask, oracle)
            assert not np.diag(mask).any() and not np.triu(mask).any()
            invalid = ~result["valid"].reshape(-1)
            assert not mask[invalid].any() and not mask[:, invalid].any()
            out["patterns"].append({"id": pattern["id"], "shape": mask.shape,
                                    "valid_targets": len(ranks), "edges": int(mask.sum()),
                                    "histories": histories})
            arrays[pattern["id"] + "_dependency_mask"] = mask
    check("H06", "all36 valid targets agree with independent physical-coordinate histories; no self/future/padding edges", h06)

    def h07(out):
        result = schedule(A, patterns[1]["delays"], K, V)
        sums = embedding_sums(result["grid"], inputs["embedding_tables"])
        out["completed_row_sums"] = sums
        for s, expected in inputs["expected_one_embedding_rows"].items():
            np.testing.assert_array_equal(sums[int(s)], expected)
        assert inputs["embedding_tables"][2][0] != [0, 0]
        arrays["one_completed_row_embeddings"] = sums
        out["audio_zero_has_nonzero_embedding"] = inputs["embedding_tables"][2][0]
        out["purpose"] = "summarize past completed rows, not feed current full targets"
    check("H07", inputs["expected_one_embedding_rows"], h07)

    def loss_material(tables):
        batch = batch_tables(tables, patterns[1]["delays"], K, V)
        z = np.broadcast_to(np.log(inputs["loss"]["probabilities"]),
                            (*batch["labels"].shape, V)).copy()
        return batch, z

    def h08(out):
        batch, z = loss_material([A, inputs["shorter"]])
        result = masked_ce(z, batch["labels"], batch["valid"])
        out["loss"] = result
        L0, L1, L2, L3 = math.log(10), math.log(5), math.log(10 / 3), math.log(5 / 2)
        sums = [3 * (L0 + L1 + L2 + L3), L0 + 2 * L1 + 2 * L2 + L3]
        expected_micro = (4 * L0 + 5 * L1 + 5 * L2 + 4 * L3) / 18
        expected_macro = .5 * (sums[0] / 12 + sums[1] / 6)
        freq = np.bincount(batch["labels"][batch["valid"]], minlength=V)
        out["observed_target_frequencies"] = freq
        out["independent_expected"] = {"sample_nll_sums": sums, "micro": expected_micro,
                                       "macro": expected_macro, "wrong_divide_30": sum(sums) / 30}
        assert list(z.shape) == inputs["loss"]["storage_shape"]
        assert result["valid_count"] == 18 and result["storage_count"] == 30
        np.testing.assert_array_equal(result["sample_valid_counts"], [12, 6])
        np.testing.assert_array_equal(freq, inputs["loss"]["expected_target_frequencies"])
        near(result["sample_nll_sums"], sums)
        near(result["loss"], expected_micro)
        near(result["macro_nonempty"], expected_macro)
        near(result["wrong_storage_denominator_diagnostic"], sum(sums) / 30)
        assert result["macro_included"] == 2 and result["macro_excluded_empty"] == 0
        arrays.update(batch_labels=batch["labels"], batch_valid=batch["valid"],
                      batch_logits=z, batch_gradient=result["gradient"])
    check("H08", inputs["loss"]["expected_micro_nll_expression"] + "; macro as frozen, 18 valid/30 stored", h08)

    def torch_loss_gradient(z, y, mask):
        tensor = torch.tensor(z, dtype=torch.float64, requires_grad=True)
        target = torch.tensor(y, dtype=torch.int64)
        selection = torch.tensor(mask, dtype=torch.bool)
        loss = F.cross_entropy(tensor[selection], target[selection], reduction="mean")
        loss.backward()
        return float(loss.detach()), tensor.grad.detach().numpy()

    def h09(out):
        batch, z = loss_material([A, inputs["shorter"]])
        labels, valid = batch["labels"], batch["valid"]
        result = masked_ce(z, labels, valid)
        # Closed form uses frozen probabilities rather than implementation softmax.
        expected = np.zeros_like(z)
        for b, s, q in np.argwhere(valid):
            for v, p in enumerate(inputs["loss"]["probabilities"]):
                expected[b, s, q, v] = (p - int(v == labels[b, s, q])) / 18
        torch_loss, torch_gradient = torch_loss_gradient(z, labels, valid)
        out["max_abs_numpy_vs_closed"] = float(np.max(np.abs(result["gradient"] - expected)))
        out["max_abs_numpy_vs_torch"] = float(np.max(np.abs(result["gradient"] - torch_gradient)))
        out["torch_loss"] = torch_loss
        near(result["loss"], torch_loss, inputs["loss"]["torch_atol"])
        near(result["gradient"], expected, inputs["loss"]["torch_atol"])
        near(result["gradient"], torch_gradient, inputs["loss"]["torch_atol"])
        assert np.all(result["gradient"][~valid] == 0)
        out["finite_differences"] = []
        epsilon = inputs["loss"]["finite_difference_epsilon"]
        for coordinate in inputs["loss"]["finite_difference_coordinates"]:
            position = tuple(coordinate)
            plus, minus = z.copy(), z.copy()
            plus[position] += epsilon
            minus[position] -= epsilon
            difference = (masked_ce(plus, labels, valid)["loss"]
                          - masked_ce(minus, labels, valid)["loss"]) / (2 * epsilon)
            analytic = float(expected[position])
            out["finite_differences"].append({"coordinate": coordinate, "difference": difference,
                                             "analytic": analytic, "absolute_error": abs(difference - analytic)})
            near(difference, analytic, inputs["loss"]["finite_difference_atol"])
        perturbed = z.copy()
        perturbed[~valid] = inputs["loss"]["padding_logit_perturbation"]
        altered = masked_ce(perturbed, labels, valid)
        altered_torch_loss, altered_torch_gradient = torch_loss_gradient(perturbed, labels, valid)
        near(altered["loss"], result["loss"])
        near(altered["gradient"], result["gradient"])
        near(altered_torch_loss, result["loss"])
        near(altered_torch_gradient, expected)
        out["padding_perturbation"] = {
            "logits": inputs["loss"]["padding_logit_perturbation"],
            "loss_difference": altered["loss"] - result["loss"],
            "max_gradient_difference": float(np.max(np.abs(altered["gradient"] - result["gradient"]))),
            "padding_gradient_max": float(np.max(np.abs(altered["gradient"][~valid]))),
        }
        arrays.update(batch_closed_gradient=expected, batch_torch_gradient=torch_gradient,
                      batch_perturbed_logits=perturbed, batch_perturbed_gradient=altered["gradient"])
    check("H09", "closed form / CPU Torch atol1e-12; four finite differences atol1e-8; padding invariant", h09)

    def h10(out):
        g = inputs["grouped_loss"]
        ordinary = grouped_loss(g["ce_values"], g["audio_weights"])
        pad = grouped_loss(g["ce_values"], g["audio_weights"], g["text_pad_coefficient"])
        out.update(ordinary=ordinary, text_alignment_PAD=pad)
        assert ordinary["audio_denominator"] == g["expected_audio_weight_sum"] == 204
        assert ordinary["audio_numerator"] == g["expected_weighted_audio_numerator"] == 318
        near(ordinary["loss"], 121 / 34)
        near(pad["loss"], 87 / 34)
        assert pad["text_loss"] == 1
    check("H10", "audio weight sum204/numerator318; ordinary121/34; PAD87/34", h10)

    def h11(out):
        item = inputs["ownership"]
        args = (item["proposed_joint_row"], item["observed_user_row"], K, V)
        out["live"] = merge_streams(*args, live=True)
        out["offline"] = merge_streams(*args, live=False)
        assert out["live"]["row"] == item["expected_live_row"]
        assert out["offline"]["row"] == item["expected_offline_row"]
        assert out["live"]["generated_indices"] == item["generated_indices_live"]
        assert out["live"]["observed_indices"] == item["observed_indices_live"]
        assert out["offline"]["generated_indices"] == list(range(7))
        assert out["offline"]["observed_indices"] == []
    check("H11", inputs["ownership"], h11)

    def h12(out):
        empty = schedule(inputs["empty"], patterns[1]["delays"], K, V)
        assert empty["status"] == "empty" and empty["rows"] == 0 and empty["ready_rows"] == []
        assert empty["valid"].shape == (0, K) and empty["grid"] == []
        assert restore(empty["grid"], 0, patterns[1]["delays"], K, V) == []
        assert missing_coordinates(0, patterns[1]["delays"], K, V, 0) == []
        assert dependency_mask(empty["valid"]).shape == (0, 0)
        empty_batch, empty_logits = loss_material([inputs["empty"]])
        empty_loss = masked_ce(empty_logits, empty_batch["labels"], empty_batch["valid"])
        storage_only = masked_ce(np.full((1, 2, K, V), 99.0),
                                 np.full((1, 2, K), -1, dtype=np.int64),
                                 np.zeros((1, 2, K), dtype=bool))
        for item in (empty_loss, storage_only):
            assert item["loss"] is None and item["gradient"] is None
            assert item["valid_count"] == 0 and item["macro_included"] == 0
            assert item["macro_excluded_empty"] == 1 and item["macro_nonempty"] is None
        batch, z = loss_material([A, inputs["shorter"], inputs["empty"]])
        mixed = masked_ce(z, batch["labels"], batch["valid"])
        baseline, baseline_z = loss_material([A, inputs["shorter"]])
        ref = masked_ce(baseline_z, baseline["labels"], baseline["valid"])
        near(mixed["loss"], ref["loss"])
        near(mixed["macro_nonempty"], ref["macro_nonempty"])
        np.testing.assert_array_equal(mixed["sample_valid_counts"], [12, 6, 0])
        assert mixed["macro_included"] == 2 and mixed["macro_excluded_empty"] == 1
        assert np.all(mixed["gradient"][2] == 0)
        out.update(empty_schedule=empty, empty_loss=empty_loss, storage_only_empty=storage_only,
                   mixed_loss=mixed)
        arrays.update(empty_valid=empty["valid"], mixed_labels=batch["labels"],
                      mixed_valid=batch["valid"], mixed_gradient=mixed["gradient"])
    check("H12", "empty means/gradient are null; mixed macro excludes exactly one empty sample", h12)

    def h13(out):
        base = {"table": [[0, 1, 2]], "delays": [0, 1, 1], "codebooks": K, "cardinality": V}
        mutations = [
            ("non_list", {"table": (0, 1, 2)}),
            ("ragged", {"table": [[0, 1, 2], [1]]}),
            ("null_ID", {"table": [[None, 1, 2]]}),
            ("negative_ID", {"table": [[-1, 1, 2]]}),
            ("ID_equal_V", {"table": [[V, 1, 2]]}),
            ("bool_ID", {"table": [[True, 1, 2]]}),
            ("float_ID", {"table": [[1.0, 1, 2]]}),
            ("K_zero", {"codebooks": 0}),
            ("K_nine", {"codebooks": 9}),
            ("T_65", {"table": [[0, 1, 2] for _ in range(65)]}),
            ("V_one", {"cardinality": 1}),
            ("V_257", {"cardinality": 257}),
            ("delay_length", {"delays": [0, 1]}),
            ("negative_delay", {"delays": [0, -1, 1]}),
            ("bool_delay", {"delays": [0, True, 1]}),
            ("float_delay", {"delays": [0, 1.0, 1]}),
            ("first_delay_nonzero", {"delays": [1, 1, 1]}),
            ("delay_above_four", {"delays": [0, 5, 1]}),
        ]
        cases = [(kind, name, schedule, {**base, **change})
                 for kind, (name, change) in enumerate(mutations, start=1)]
        damaged = schedule(A, patterns[1]["delays"], K, V)["grid"]
        damaged[1][0] = None
        cases.append((19, "valid_inverse_cell_null", restore,
                      {"grid": damaged, "frames": len(A), "delays": patterns[1]["delays"],
                       "codebooks": K, "cardinality": V}))
        batch, z = loss_material([A, inputs["shorter"]])
        for name, value in [("NaN_logit_even_in_padding", math.nan),
                            ("Infinity_logit_even_in_padding", math.inf)]:
            bad = z.copy()
            bad[1, 4, 2, 3] = value
            cases.append((20, name, masked_ce,
                          {"logits": bad, "labels": batch["labels"], "valid": batch["valid"]}))
        out["cases"] = []
        for kind, name, function, arguments in cases:
            item = {"kind": kind, "name": name, "function": function.__name__,
                    "arguments": clean(arguments), "rejected": False}
            out["cases"].append(item)
            try:
                function(**arguments)
            except ValueError as exc:
                item.update(rejected=True, exception_type=type(exc).__name__, message=str(exc))
            else:
                raise AssertionError("Expected rejection: " + name)
        out["rejection_kinds"] = len({case[0] for case in cases})
        out["rejection_calls"] = len(cases)
        assert out["rejection_kinds"] == inputs["rejection_kinds"] == 20
        assert out["rejection_calls"] == inputs["rejection_calls"] == 21
    check("H13", "twenty declared rejection kinds, twenty-one actual calls, each ValueError", h13)

    assert all(array.dtype != object for array in arrays.values())
    np.savez(output / "arrays.npz", **arrays)
    report = {
        "kind": "author_codec_schedule_CPU_arithmetic_not_audio_generation",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "environment": {"python": platform.python_version(), "numpy": np.__version__,
                        "torch": torch.__version__, "torch_cuda_build": torch.version.cuda,
                        "device": "cpu", "dtype": "float64", "torch_threads": torch.get_num_threads()},
        "preexecution_receipt": identity(receipt_path), "frozen_inputs": frozen,
        "implementation": [identity(HERE / "codec_schedule.py"), identity(Path(__file__))],
        "checks": clean(checks), "passed": sum(c["passed"] for c in checks), "total": len(checks),
        "artifacts": [identity(output / "authored-inputs.json"), identity(output / "arrays.npz")],
        "array_contract": {"missing_grid_or_source_coordinate": -1,
                           "interpretation": "numeric storage encoding of None, never a codec ID; use the saved bool valid mask",
                           "names": sorted(arrays), "object_or_pickled_arrays": False},
        "not_run": ["upstream code", "RVQ", "Transformer", "audio encoding/decoding", "speech generation",
                    "weights download", "listening", "training", "GPU", "network/latency measurement"],
    }
    (output / "report.json").write_bytes(
        (json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"))
    print(json.dumps({"passed": report["passed"], "total": report["total"],
                      "report": identity(output / "report.json")}))
    return report["passed"] == report["total"] == 13


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    raise SystemExit(0 if run(arguments.output) else 1)
