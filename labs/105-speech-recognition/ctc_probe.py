"""Run the twelve predeclared CPU arithmetic/operator checks once per output."""
import argparse
import hashlib
import json
import math
import platform
from pathlib import Path

import numpy as np
import torch
from ctc_math import (
    collapse, minimum_steps, forward_backward, enumerate_paths,
    oracle_posterior, log_softmax,
)

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
P = np.array([[.2, .6, .2], [.5, .4, .1], [.2, .2, .6]], dtype=np.float64)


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
        return "NaN" if math.isnan(value) else ("Infinity" if value > 0 else "-Infinity")
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


def torch_single(probabilities, target, length=None, zero_infinity=False):
    logits = torch.tensor(np.log(probabilities), dtype=torch.float64,
                          device="cpu", requires_grad=True)
    lp = logits.log_softmax(-1)
    loss = torch.nn.functional.ctc_loss(
        lp, torch.tensor(target, dtype=torch.long), torch.tensor(
            len(probabilities) if length is None else length),
        torch.tensor(len(target)), reduction="none", zero_infinity=zero_infinity)
    loss.backward()
    return float(loss.detach()), logits.grad.detach().numpy()


def run(output):
    if output.exists():
        raise FileExistsError("Preserve existing evidence; choose a new output directory")
    output.mkdir(parents=True)
    torch.set_num_threads(1)
    if torch.__version__ != "2.9.1+cpu" or np.__version__ != "2.3.5":
        raise RuntimeError("Environment differs from CTC_SPEC_V1")
    inputs = {"origin": "author_specified_probabilities_not_model_output",
              "symbols": ["blank", "看", "书"], "P": P.tolist(),
              "target": [1, 2], "greedy_counterexample": [[.6, .4], [.6, .4]]}
    (output / "authored-inputs.json").write_text(
        json.dumps(inputs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    checks = []

    def check(name, passed, observed):
        checks.append({"id": name, "passed": bool(passed), "observed": clean(observed)})

    cases = [((), ()), ((0,), ()), ((1, 1), (1,)),
             ((1, 0, 1), (1, 1)), ((0, 1, 1, 0, 2, 2), (1, 2)),
             ((1, 2, 1), (1, 2, 1)), ((0, 0, 0), ()),
             ((1, 1, 0, 0, 1, 1), (1, 1))]
    collapsed = [{"path": p, "expected": e, "actual": collapse(p)} for p, e in cases]
    check("C01", all(r["expected"] == r["actual"] for r in collapsed), collapsed)
    paths, grouped = enumerate_paths(P)
    dp_results = [(label, forward_backward(np.log(P), label)) for label in grouped]
    errors = [abs(math.exp(r["log_probability"]) - grouped[label])
              for label, r in dp_results]
    check("C02", len(paths) == 27 and abs(sum(grouped.values()) - 1) < 1e-12
          and max(errors) < 1e-12,
          {"paths": len(paths), "label_sequences": len(grouped),
           "total_mass": sum(grouped.values()), "max_error": max(errors)})
    result = forward_backward(np.log(P), [1, 2])
    selected = [p for p in paths if p["label"] == (1, 2)]
    expected_alpha = np.array([[.2, .6, 0, 0, 0], [.1, .32, .3, .06, 0],
                               [.02, .084, .124, .408, .012]])
    alpha_error = np.max(np.abs(np.exp(result["alpha_log"]) - expected_alpha))
    check("C03", len(selected) == 5 and abs(grouped[(1, 2)] - .42) < 1e-12
          and alpha_error < 1e-12, {"selected_paths": selected,
          "probability": grouped[(1, 2)], "alpha_probability": np.exp(result["alpha_log"]),
          "max_alpha_error": alpha_error})
    short = forward_backward(np.log(P[:2]), [1, 1])
    repeated = forward_backward(np.log(P), [1, 1])
    check("C04", minimum_steps([1, 1]) == 3 and math.isinf(short["loss"])
          and abs(math.exp(repeated["log_probability"]) - .06) < 1e-12,
          {"minimum_steps": 3, "short_loss": short["loss"],
           "three_step_probability": math.exp(repeated["log_probability"])})
    oracle = oracle_posterior(paths, [1, 2], 3, 3)
    posterior_error = np.max(np.abs(result["posterior"] - oracle))
    mass_error = np.max(np.abs(result["joint_log_probability_per_time"]
                              - result["log_probability"]))
    check("C05", posterior_error < 1e-12 and mass_error < 1e-12
          and np.max(np.abs(result["posterior"].sum(axis=1) - 1)) < 1e-12,
          {"posterior": result["posterior"], "oracle": oracle,
           "posterior_error": posterior_error, "joint_log_error": mass_error})
    eps = 1e-6
    logits = np.log(P)
    numeric = np.empty_like(P)
    for index in np.ndindex(*P.shape):
        plus, minus = logits.copy(), logits.copy()
        plus[index] += eps
        minus[index] -= eps
        numeric[index] = (forward_backward(log_softmax(plus), [1, 2])["loss"] -
                          forward_backward(log_softmax(minus), [1, 2])["loss"]) / (2 * eps)
    torch_loss, torch_gradient = torch_single(P, [1, 2])
    finite_difference_error = np.max(np.abs(numeric - result["gradient_logits"]))
    torch_error = np.max(np.abs(torch_gradient - result["gradient_logits"]))
    check("C06", finite_difference_error < 2e-8 and torch_error < 1e-12
          and abs(torch_loss - result["loss"]) < 1e-12,
          {"loss": result["loss"], "torch_loss": torch_loss,
           "gradient_logits": result["gradient_logits"], "numeric_gradient": numeric,
           "torch_gradient": torch_gradient, "finite_difference_error": finite_difference_error,
           "torch_gradient_error": torch_error})
    counter = np.array([[.6, .4], [.6, .4]])
    four, distribution = enumerate_paths(counter)
    greedy = tuple(np.argmax(counter, axis=1).tolist())
    best = max(distribution, key=distribution.get)
    check("C07", collapse(greedy) == () and best == (1,)
          and abs(distribution[()] - .36) < 1e-12
          and abs(distribution[(1,)] - .64) < 1e-12,
          {"paths": four, "greedy_path": greedy, "greedy_label": collapse(greedy),
           "label_distribution": [{"label": k, "probability": v} for k, v in distribution.items()]})
    padded = np.vstack([P, [.01, .98, .01]])
    masked_loss, masked_grad = torch_single(padded, [1, 2], length=3)
    wrong_loss, _ = torch_single(padded, [1, 2])
    check("C08", abs(masked_loss - result["loss"]) < 1e-12
          and np.all(masked_grad[-1] == 0) and abs(wrong_loss - masked_loss) > 1e-4,
          {"padded_shape": padded.shape, "input_length": 3, "masked_loss": masked_loss,
           "wrong_full_length_loss": wrong_loss, "padded_gradient": masked_grad[-1]})
    batch = torch.tensor(np.stack([np.log(P), np.log(P)], axis=1), dtype=torch.float64).log_softmax(-1)
    target, in_lengths, out_lengths = (torch.tensor([1, 2, 1]), torch.tensor([3, 3]),
                                      torch.tensor([2, 1]))
    reduction = {name: torch.nn.CTCLoss(reduction=name)(batch, target, in_lengths,
                                                     out_lengths).detach().numpy()
                 for name in ["none", "sum", "mean"]}
    expected = np.array([-math.log(.42), -math.log(.208)])
    expected_mean = (expected[0] / 2 + expected[1]) / 2
    check("C09", np.max(np.abs(reduction["none"] - expected)) < 1e-12
          and abs(float(reduction["sum"]) - sum(expected)) < 1e-12
          and abs(float(reduction["mean"]) - expected_mean) < 1e-12,
          {"reductions": reduction, "expected_none": expected,
           "ordinary_sample_mean": expected.mean(), "total_target_normalized": sum(expected) / 3})
    infinite_loss, infinite_gradient = torch_single(P[:2], [1, 1])
    zero_loss, zero_gradient = torch_single(P[:2], [1, 1], zero_infinity=True)
    check("C10", math.isinf(infinite_loss) and zero_loss == 0 and np.all(zero_gradient == 0),
          {"default_loss": infinite_loss, "default_gradient": infinite_gradient,
           "zero_infinity_loss": zero_loss, "zero_infinity_gradient": zero_gradient,
           "valid_training_example": False})
    empty = forward_backward(np.log(P), [])
    empty_torch, _ = torch_single(P, [])
    long = forward_backward(np.full((2000, 2), math.log(.5)), [])
    underflow = math.prod([.5] * 2000)
    check("C11", abs(empty["loss"] + math.log(.02)) < 1e-12
          and abs(empty_torch - empty["loss"]) < 1e-12 and underflow == 0
          and abs(long["loss"] - 2000 * math.log(2)) < 1e-9,
          {"empty_target_loss": empty["loss"], "torch_empty_loss": empty_torch,
           "long_time": 2000, "direct_product": underflow, "log_dp_loss": long["loss"]})
    invalid = [
        ("empty_time", np.empty((0, 3)), [1], None),
        ("one_axis", np.log(P[0]), [1], None),
        ("not_normalized", np.log(P * 2), [1], None),
        ("NaN", np.array([[np.nan, -.5]]), [1], None),
        ("positive_infinity", np.array([[np.inf, -.5]]), [1], None),
        ("blank_target", np.log(P), [0], None),
        ("fractional_target", np.log(P), [1.5], None),
        ("out_of_range_target", np.log(P), [3], None),
        ("zero_length", np.log(P), [1], 0),
        ("oversize_length", np.log(P), [1], 4),
        ("boolean_length", np.log(P), [1], True),
    ]
    rejected = []
    for name, lp, labels, length in invalid:
        try:
            forward_backward(lp, labels, length)
        except ValueError as error:
            rejected.append({"name": name, "message": str(error)})
    check("C12", len(rejected) == len(invalid), rejected)
    np.savez(output / "ctc-state-tables.npz", probabilities=P,
             alpha_log=result["alpha_log"], beta_future_log=result["beta_future_log"],
             posterior=result["posterior"], gradient_logits=result["gradient_logits"])
    (output / "enumerated-paths.json").write_text(json.dumps(
        clean(paths), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = {
        "kind": "author_CTC_arithmetic_and_actual_CPU_loss_operator",
        "environment": {"python": platform.python_version(), "numpy": np.__version__,
                        "torch": torch.__version__, "torch_git": torch.version.git_version,
                        "device": "cpu", "dtype": "float64", "torch_threads": 1},
        "sources": [identity(HERE / n) for n in
                    ["CTC_SPEC_V1.md", "ctc_math.py", "ctc_probe.py"]],
        "artifacts": [identity(p) for p in sorted(output.iterdir())],
        "checks": checks, "passed": sum(c["passed"] for c in checks), "total": len(checks),
        "limits": {"acoustic_model": False, "audio_recognition": False,
                   "training": False, "gpu": False, "listening": False,
                   "native_kernel_source_audit": False},
    }
    (output / "report.json").write_text(
        json.dumps(clean(report), ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8")
    print(json.dumps({"passed": report["passed"], "total": len(checks),
                      "output": str(output), "failures": [c["id"] for c in checks if not c["passed"]]}))
    if report["passed"] != len(checks):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=HERE / "results" / "ctc-v1")
    run(parser.parse_args().output.resolve())
