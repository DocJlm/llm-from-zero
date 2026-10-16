"""Run thirteen predeclared author/CPU checks into a fresh evidence directory."""
import argparse
import hashlib
import json
import math
import platform
import traceback
from pathlib import Path

import numpy as np
import torch
from condition_duration import (
    conditional_mse, gaussian_mixture_logpdf, expand_duration,
    duration_loss_gradient, masked_mse, round_durations, pitch_conditions,
    energy_definitions, authored_recurrence, stop_trace,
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
        return {key: clean(v) for key, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


def near(actual, expected, atol=1e-12):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=atol)


def run(output):
    output = output.resolve()
    if not output.is_relative_to(ROOT) or output.exists():
        raise ValueError("Choose a new output directory inside this repository")
    receipt_path = ROOT / "research/speech-generation-intake-acceptance-v1.json"
    receipt = json.loads(receipt_path.read_text("utf-8"))
    frozen_paths = {"labs/106-speech-generation/CONDITION_DURATION_SPEC_V1.md",
                    "labs/106-speech-generation/authored-inputs-v1.json"}
    frozen = [e for e in receipt["files"] if e["path"] in frozen_paths]
    if len(frozen) != 2 or any(identity(ROOT / e["path"]) != e for e in frozen):
        raise ValueError("Preexecution spec/input differs from the committed receipt")
    inputs = json.loads((HERE / "authored-inputs-v1.json").read_text("utf-8"))
    torch.set_num_threads(1)
    output.mkdir(parents=True)
    (output / "authored-inputs.json").write_bytes((HERE / "authored-inputs-v1.json").read_bytes())
    checks, arrays = [], {}
    d = inputs["duration"]
    h = np.array(d["features"], dtype=np.float64)
    durations = d["counts"]

    def check(name, function):
        try:
            observed = function()
            checks.append({"id": name, "passed": True, "observed": clean(observed)})
        except Exception as exc:
            checks.append({"id": name, "passed": False, "error": repr(exc),
                           "traceback": traceback.format_exc()})

    def g01():
        item = inputs["condition_targets"]
        targets = np.array(item["targets"])
        mean_prediction = np.tile(item["unconditional_mean"], (2, 1))
        constant = np.tile(targets[0], (2, 1))
        a = conditional_mse(targets, mean_prediction, item["weights"])
        b = conditional_mse(targets, constant, item["weights"])
        c = conditional_mse(targets, targets, item["weights"])
        near([a["weighted_loss"], b["weighted_loss"], c["weighted_loss"]], [1, 2, 0])
        return {"mean_prediction": mean_prediction, "mean_case": a,
                "fixed_first_target_case": b, "observed_condition_case": c}
    check("G01", g01)

    def g02():
        m = inputs["gaussian_mixture"]
        results = [gaussian_mixture_logpdf(x, m["means"], m["standard_deviations"], m["weights"])
                   for x in m["query_values"]]
        direct = [sum(w * math.exp(-.5 * ((x - mu) / sigma) ** 2) /
                      (sigma * math.sqrt(2 * math.pi))
                      for mu, sigma, w in zip(m["means"], m["standard_deviations"], m["weights"]))
                  for x in m["query_values"]]
        c = -.5 * math.log(2 * math.pi * .25)
        near(results[0]["logpdf"], c - 2)
        near(results[1]["logpdf"], c + math.log((1 + math.exp(-8)) / 2))
        near(results[1]["logpdf"], results[2]["logpdf"])
        near([math.exp(r["logpdf"]) for r in results[:3]], direct[:3])
        assert results[1]["logpdf"] > results[0]["logpdf"]
        assert direct[-1] == 0 and math.isfinite(results[-1]["logpdf"])
        return {"results": results, "direct_density": direct,
                "negative_log_density_can_be_negative_in_other_distributions": True}
    check("G02", g02)

    def g03():
        result = expand_duration(h, durations)
        oracle = np.array([list(h[i]) for i, count in enumerate(durations) for _ in range(count)])
        np.testing.assert_array_equal(result["expanded"], oracle)
        np.testing.assert_array_equal(result["frame_ids"], d["expected_frame_ids"])
        np.testing.assert_array_equal(result["repeat_matrix"].sum(0), durations)
        np.testing.assert_array_equal(result["repeat_matrix"].sum(1), np.ones(6))
        np.testing.assert_array_equal(result["intervals"], [[0, 2], [2, 2], [2, 5], [5, 6]])
        arrays.update(repeat_matrix=result["repeat_matrix"], expanded=result["expanded"],
                      frame_ids=result["frame_ids"])
        return result
    check("G03", g03)

    def g04():
        a = expand_duration(h, durations)
        b = expand_duration(h, d["alternative_same_length"])
        changed = np.where(a["frame_ids"] != b["frame_ids"])[0]
        delta = b["expanded"] - a["expanded"]
        np.testing.assert_array_equal(changed, [1])
        near(np.sum(delta ** 2), 145)
        near(np.mean(delta ** 2), 145 / 12)
        return {"original_ids": a["frame_ids"], "alternative_ids": b["frame_ids"],
                "different_frames": changed, "delta": delta,
                "squared_sum": float(np.sum(delta ** 2)), "mse": float(np.mean(delta ** 2))}
    check("G04", g04)

    def g05():
        result = duration_loss_gradient(h, durations, np.zeros((6, 2)))
        expected = np.array([[1/3, 0], [0, 0], [0, 1], [-1/6, 1/6]])
        near(result["loss"], 16 / 12)
        near(result["gradient"], expected)
        # Independent scatter visits individual frames and feature coordinates.
        scatter = np.zeros_like(h)
        for item, count in enumerate(durations):
            for _ in range(count):
                for feature in range(h.shape[1]):
                    scatter[item, feature] += 2 * h[item, feature] / 12
        near(result["gradient"], scatter)
        numeric = np.zeros_like(h)
        epsilon = d["finite_difference_epsilon"]
        for index in np.ndindex(h.shape):
            plus, minus = h.copy(), h.copy()
            plus[index] += epsilon
            minus[index] -= epsilon
            numeric[index] = (duration_loss_gradient(plus, durations, np.zeros((6, 2)))["loss"] -
                              duration_loss_gradient(minus, durations, np.zeros((6, 2)))["loss"]) / (2 * epsilon)
        near(result["gradient"], numeric, atol=1e-8)
        th = torch.tensor(h, dtype=torch.float64, requires_grad=True)
        expanded = torch.repeat_interleave(th, torch.tensor(durations), dim=0)
        torch_loss = torch.mean(expanded.square())
        torch_loss.backward()
        tg = th.grad.detach().numpy()
        near(result["gradient"], tg)
        arrays.update(analytic_gradient=result["gradient"], finite_difference_gradient=numeric,
                      torch_gradient=tg)
        return {"loss": result["loss"], "analytic": result["gradient"], "scatter": scatter,
                "finite_difference": numeric, "torch_gradient": tg,
                "finite_difference_max_error": float(np.max(np.abs(numeric - result["gradient"]))),
                "torch_max_error": float(np.max(np.abs(tg - result["gradient"])))}
    check("G05", g05)

    def make_batch():
        first = expand_duration(h, durations)["expanded"]
        second = expand_duration(d["second_features"], d["second_counts"])["expanded"]
        p = np.full((2, d["storage_frames"], h.shape[1]), d["padding_prediction"], dtype=np.float64)
        p[0, :len(first)] = first
        p[1, :len(second)] = second
        return p, np.full_like(p, d["target_value"]), [len(first), len(second)]

    def g06():
        p, target, lengths = make_batch()
        r = masked_mse(p, target, lengths)
        near(r["per_sample_numerators"], [16, 7])
        near(r["per_sample_denominators"], [12, 6])
        near(r["loss"], 23 / 18)
        near(r["macro_nonempty"], 1.25)
        near(r["masked_numerator_over_storage"], 23 / 32)
        # Full-storage oracle includes fourteen padded coordinates of value99.
        near(r["unmasked_storage_mean"], (23 + 14 * 99 ** 2) / 32)
        pt = torch.tensor(p, dtype=torch.float64, requires_grad=True)
        mask = torch.arange(p.shape[1])[None, :] < torch.tensor(lengths)[:, None]
        tl = (pt.square() * mask[:, :, None]).sum() / (sum(lengths) * p.shape[-1])
        tl.backward()
        near(r["gradient"], pt.grad.numpy())
        assert np.all(r["gradient"][~r["mask"]] == 0)
        arrays.update(batch_prediction=p, batch_target=target, valid_mask=r["mask"],
                      batch_gradient=r["gradient"])
        return {**r, "torch_loss": float(tl.detach()),
                "all_padded_gradients_zero": bool(np.all(pt.grad.numpy()[~r["mask"]] == 0))}
    check("G06", g06)

    def g07():
        item = inputs["rounding"]
        a = round_durations(item["linear_predictions"])
        b = round_durations(durations, item["alpha"])
        assert a["half_up"] == item["half_up_expected"]
        np.testing.assert_array_equal(a["ties_to_even"], [0, 2, 2, 0])
        assert b["half_up"] == item["scaled_counts_expected"] and b["total"] == 4
        values = np.array(durations, dtype=np.float64)
        logs, back = np.log1p(values), np.expm1(np.log1p(values))
        near(back, values)
        return {"tie_example": a, "scale_example": b, "unrounded_total": sum(durations) * item["alpha"],
                "log1p": logs, "expm1_roundtrip": back,
                "roundtrip_max_error": float(np.max(np.abs(values - back)))}
    check("G07", g07)

    def g08():
        p = inputs["pitch"]
        r = pitch_conditions(p["f0_hz"], p["voiced"], p["multiplier"])
        assert r["scaled_hz"] == p["expected_scaled_hz"] and r["voiced"] == p["voiced"]
        near(r["interpolated_hz"], p["expected_interpolated_hz"])
        near(r["semitones"], 12)
        absent = pitch_conditions([None, None], [False, False], 2)
        assert absent["interpolated_hz"] is None and absent["scaled_hz"] == [None, None]
        return {"mixed_voicing": r, "entirely_unobserved": absent}
    check("G08", g08)

    def g09():
        e = inputs["energy"]
        r = energy_definitions(e["stft_magnitudes"])
        for k in ["amplitude_l2", "sum_squared", "mean_squared"]:
            near(r[k], e["expected_" + k])
        return r
    check("G09", g09)

    def g10():
        r = inputs["recurrence"]
        teacher = authored_recurrence(r["target"], r["initial"], r["increment"], True)
        free = authored_recurrence(r["target"], r["initial"], r["increment"], False)
        near(teacher["inputs"], r["teacher_forced_inputs"])
        near(teacher["outputs"], r["teacher_forced_outputs"])
        near(free["outputs"], r["free_outputs"])
        near(teacher["mse"], .04)
        near(free["mse"], 14 / 75)
        assert teacher["input_provenance"][1:] == ["reference_previous"] * 2
        assert free["input_provenance"][1:] == ["predicted_previous"] * 2
        return {"teacher_forcing": teacher, "free_running": free}
    check("G10", g10)

    def g11():
        s = inputs["stopping"]
        complete = stop_trace(s["probabilities"], s["threshold"], s["max_steps"])
        truncated = stop_trace(s["truncated_probabilities"], s["threshold"], s["max_steps"])
        assert complete == {"state": "completed", "reason": "strict_threshold_exceeded",
                            "stop_index": 2, "frames_consumed": 3}
        assert truncated == {"state": "truncated", "reason": "step_budget",
                             "stop_index": None, "frames_consumed": 3}
        return {"completed": complete, "truncated": truncated}
    check("G11", g11)

    def g12():
        empty = expand_duration(h, [0, 0, 0, 0])
        assert empty["expanded"].shape == (0, 2)
        np.testing.assert_array_equal(empty["intervals"], np.zeros((4, 2), dtype=np.int64))
        empty_loss = duration_loss_gradient(h, [0, 0, 0, 0], np.zeros((0, 2)))
        assert empty_loss["loss"] is None and empty_loss["gradient"] is None
        storage_empty = masked_mse(np.zeros((1, 0, 2)), np.zeros((1, 0, 2)), [0])
        assert storage_empty["loss"] is None and storage_empty["gradient"] is None
        p, target, lengths = make_batch()
        augmented = np.concatenate([p, np.full_like(p[:1], 99)], axis=0)
        mixed = masked_mse(augmented, np.zeros_like(augmented), lengths + [0])
        near(mixed["loss"], 23 / 18)
        near(mixed["macro_nonempty"], 1.25)
        assert mixed["macro_included"] == 2 and mixed["macro_excluded_empty"] == 1
        return {"empty_expansion": empty, "empty_loss": empty_loss, "empty_batch": storage_empty,
                "mixed_nonempty_and_empty": mixed}
    check("G12", g12)

    def g13():
        cases = [
            ("negative_duration", expand_duration, [[[1]], [-1]]),
            ("fractional_duration", expand_duration, [[[1]], [1.5]]),
            ("boolean_duration", expand_duration, [[[1]], [True]]),
            ("duration_length", expand_duration, [[[1], [2]], [1]]),
            ("duration_scalar_array", expand_duration, [[[1]], np.array(1)]),
            ("NaN_feature", expand_duration, [[[math.nan]], [0]]),
            ("Inf_feature", expand_duration, [[[math.inf]], [1]]),
            ("zero_feature_dimension", expand_duration, [[[]], [1]]),
            ("empty_items", expand_duration, [np.empty((0, 2)), []]),
            ("frame_budget", expand_duration, [[[1]], [65]]),
            ("boolean_budget", expand_duration, [[[1]], [1], True]),
            ("zero_alpha", round_durations, [[1], 0]),
            ("negative_alpha", round_durations, [[1], -1]),
            ("infinite_alpha", round_durations, [[1], math.inf]),
            ("negative_linear_duration", round_durations, [[-1], 1]),
            ("rounded_budget", round_durations, [[64], 2]),
            ("zero_voiced_F0", pitch_conditions, [[0], [True]]),
            ("missing_voiced_F0", pitch_conditions, [[None], [True]]),
            ("nonmissing_unvoiced_F0", pitch_conditions, [[100], [False]]),
            ("nonboolean_voiced", pitch_conditions, [[100], [1]]),
            ("unmatched_voiced", pitch_conditions, [[100], []]),
            ("NaN_voiced_F0", pitch_conditions, [[math.nan], [True]]),
            ("negative_pitch_factor", pitch_conditions, [[100], [True], -1]),
            ("unnormalized_weights", gaussian_mixture_logpdf, [0, [-1, 1], [.5, .5], [.4, .4]]),
            ("negative_weights", gaussian_mixture_logpdf, [0, [-1, 1], [.5, .5], [-.5, 1.5]]),
            ("zero_sigma", gaussian_mixture_logpdf, [0, [-1, 1], [0, .5], [.5, .5]]),
            ("NaN_query", gaussian_mixture_logpdf, [math.nan, [0], [1], [1]]),
            ("negative_magnitude", energy_definitions, [[-3, 4]]),
            ("NaN_stop", stop_trace, [[.1, math.nan, .9]]),
            ("invalid_threshold", stop_trace, [[.1, .2, .9], 1.1]),
            ("invalid_probability", stop_trace, [[.1, -.2, .9]]),
            ("boolean_steps", stop_trace, [[.1, .2, .9], .5, True]),
            ("oversize_length", masked_mse, [np.zeros((1, 3, 2)), np.zeros((1, 3, 2)), [4]]),
            ("boolean_length", masked_mse, [np.zeros((1, 3, 2)), np.zeros((1, 3, 2)), [True]]),
            ("NaN_even_in_padding", masked_mse, [np.array([[[1.], [math.nan]]]), np.zeros((1, 2, 1)), [1]]),
        ]
        rejected = []
        for name, function, args in cases:
            try:
                function(*args)
            except ValueError as exc:
                rejected.append({"name": name, "function": function.__name__, "arguments": clean(args),
                                 "error": str(exc)})
            else:
                raise AssertionError(f"Expected rejection: {name}")
        return {"rejected_count": len(rejected), "rejected": rejected}
    check("G13", g13)

    np.savez(output / "arrays.npz", **arrays)
    report = {
        "kind": "author_condition_duration_CPU_arithmetic_not_speech_synthesis",
        "environment": {"python": platform.python_version(), "numpy": np.__version__,
                        "torch": torch.__version__, "torch_cuda_build": torch.version.cuda,
                        "device": "cpu", "dtype": "float64", "torch_threads": torch.get_num_threads()},
        "preexecution_receipt": identity(receipt_path),
        "frozen_inputs": frozen,
        "implementation": [identity(HERE / "condition_duration.py"), identity(Path(__file__))],
        "checks": checks, "passed": sum(c["passed"] for c in checks), "total": len(checks),
        "artifacts": [identity(output / "authored-inputs.json"), identity(output / "arrays.npz")],
        "not_run": ["acoustic model", "TTS", "MFA", "WORLD", "CWT", "vocoder",
                    "weights download", "audio generation", "listening", "training", "GPU"],
    }
    (output / "report.json").write_text(json.dumps(clean(report), ensure_ascii=False, indent=2,
                                                  allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"passed": report["passed"], "total": report["total"],
                      "report": identity(output / "report.json")}))
    return report["passed"] == report["total"] == 13


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.output) else 1)
