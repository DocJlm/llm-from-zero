"""Bounded CPU solver/source-interface checks; no learned weights or training."""
from __future__ import annotations

import abc
import ast
from datetime import datetime, timezone
import hashlib
import itertools
import json
import math
from pathlib import Path
import platform
import sys
import traceback
import types
import typing

ROOT = Path(__file__).resolve().parents[2]
BASE = ".references/multimodal-flow/sd3-solvers-v1/"
OUT = ROOT / "labs/111-flow-matching/results/a-solvers-sd3-v1.json"
assert not OUT.exists(), "Preserve the first report, including any failure."
sys.path.insert(0, str(ROOT / BASE / "torchdiffeq-src"))
import torch
import torchdiffeq
from torchdiffeq import odeint

torch.set_num_threads(1)
DTYPE = torch.float64
CASES = []
EXTRACTIONS = []


def identity(p):
    b = (ROOT / p).read_bytes()
    return {"path": p, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def case(name):
    def decorate(fn):
        try:
            evidence = fn()
            CASES.append({"name": name, "passed": True, "evidence": evidence})
        except Exception as exc:
            CASES.append({"name": name, "passed": False, "exception": type(exc).__name__,
                          "message": str(exc), "traceback": traceback.format_exc()})
        return fn
    return decorate


def tensor(value):
    return torch.tensor(value, dtype=DTYPE, device="cpu")


def extract(path, names, namespace, parent=None, strip_cuda_autocast=False):
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    nodes = tree.body if parent is None else next(x for x in tree.body if getattr(x, "name", None) == parent).body
    chosen = [x for x in nodes if isinstance(x, (ast.FunctionDef, ast.ClassDef)) and x.name in names]
    assert {x.name for x in chosen} == set(names)
    for node in chosen:
        EXTRACTIONS.append({"source": identity(path), "symbol": f"{parent + '.' if parent else ''}{node.name}",
                            "lines": [node.lineno, node.end_lineno],
                            "adaptation": "remove CUDA autocast decorator only; retain no_grad" if strip_cuda_autocast else "none"})
        if strip_cuda_autocast:
            assert isinstance(node, ast.FunctionDef)
            node.decorator_list = [d for d in node.decorator_list if not
                                  (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == "autocast")]
    module = ast.Module(body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0)] + chosen, type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(ROOT / path), "exec"), namespace)


class Counted:
    def __init__(self):
        self.calls = self.steps = 0
        self.times = []

    def __call__(self, t, y):
        self.calls += 1
        assert self.calls <= 5000, "bounded numerical example exceeded call cap"
        self.times.append(float(t))
        return y

    def callback_step(self, t0, y0, dt):
        self.steps += 1


class AdaptiveCounted(Counted):
    def __init__(self):
        super().__init__()
        self.accepted = self.rejected = 0

    def callback_accept_step(self, t0, y0, dt):
        self.accepted += 1

    def callback_reject_step(self, t0, y0, dt):
        self.rejected += 1


inputs = []
for path in ("research/manifests/multimodal-flow-sd3-solvers-v1.json", "research/manifests/multimodal-flow-ode-runtime-v1.json"):
    inputs.append(identity(path))
    manifest = json.loads((ROOT / path).read_text(encoding="utf-8"))
    assert manifest["complete"] and not manifest["failures"]
    for item in manifest["files"]:
        actual = identity(item["path"])
        assert actual["sha256"] == item["sha256"]
        inputs.append(actual)
assert Path(torchdiffeq.__file__).resolve().is_relative_to((ROOT / BASE / "torchdiffeq-src").resolve())


@case("fixed_steps_output_grid_and_actual_NFE")
def _():
    rows = []
    for method, stages in (("euler", 1), ("midpoint", 2), ("heun2", 2), ("rk4", 4)):
        endpoints = []
        for size in (2, 11):
            f = Counted()
            sol = odeint(f, tensor([1]), torch.linspace(0, 1, size, dtype=DTYPE), method=method,
                         options={"step_size": 0.1})
            assert f.steps == 10 and f.calls == 10 * stages
            endpoints.append(float(sol[-1]))
            rows.append({"method": method, "output_positions": size, "accepted_fixed_steps": f.steps,
                         "calls": f.calls, "endpoint": float(sol[-1]), "abs_error_to_e": abs(float(sol[-1]) - math.e)})
        assert endpoints[0] == endpoints[1]
    return rows


@case("fixed_solver_without_step_size_uses_requested_grid")
def _():
    rows = []
    for size in (2, 6):
        f = Counted()
        sol = odeint(f, tensor([1]), torch.linspace(0, 1, size, dtype=DTYPE), method="euler")
        assert f.calls == size - 1
        rows.append({"outputs": size, "calls": f.calls, "endpoint": float(sol[-1])})
    assert rows[0]["endpoint"] != rows[1]["endpoint"]
    return rows


@case("cubic_output_interpolation_can_add_calls")
def _():
    rows = []
    for interp in ("linear", "cubic"):
        f = Counted()
        sol = odeint(f, tensor([1]), torch.linspace(0, 1, 11, dtype=DTYPE), method="euler",
                     options={"step_size": 0.25, "interp": interp})
        rows.append({"interpolation": interp, "steps": f.steps, "calls": f.calls, "endpoint": float(sol[-1])})
    assert [r["calls"] for r in rows] == [4, 14]
    assert rows[0]["endpoint"] == rows[1]["endpoint"]
    return rows


@case("adaptive_rejections_count_even_when_no_new_output")
def _():
    rows = []
    for size in (2, 11):
        f = AdaptiveCounted()
        sol = odeint(f, tensor([1]), torch.linspace(0, 1, size, dtype=DTYPE), method="dopri5",
                     atol=1e-11, rtol=1e-9, options={"first_step": 1.0, "max_num_steps": 1000})
        assert f.steps == f.accepted + f.rejected and f.rejected > 0
        assert f.calls == 1 + 6 * f.steps  # explicit first_step, no jumps, DOPRI reuse
        assert abs(float(sol[-1]) - math.e) < 1e-7
        rows.append({"outputs": size, "attempts": f.steps, "accepted": f.accepted,
                     "rejected": f.rejected, "calls": f.calls, "last_field_time": max(f.times),
                     "endpoint": float(sol[-1]), "error_to_e": abs(float(sol[-1]) - math.e)})
    assert rows[0]["calls"] == rows[1]["calls"]
    return rows


@case("adaptive_RMS_norm_is_a_batch_contract")
def _():
    from torchdiffeq._impl.misc import _rms_norm, _compute_error_ratio
    single = float(_compute_error_ratio(tensor([2]), 0, 1, tensor([0]), tensor([0]), _rms_norm))
    batched = float(_compute_error_ratio(tensor([2, 0, 0, 0]), 0, 1, tensor([0, 0, 0, 0]), tensor([0, 0, 0, 0]), _rms_norm))
    assert single == 2 and batched == 1
    return {"single_scaled_error": single, "same_error_with_three_zeros": batched,
            "single_accept": single <= 1, "batch_accept": batched <= 1,
            "claim": "criterion demonstration only; no general performance conclusion"}


@case("smaller_step_does_not_remove_field_bias")
def _():
    rows = []
    for n in (4, 16):
        sol = odeint(lambda t, y: torch.ones_like(y) * 1.1, tensor([0]), tensor([0, 1]), method="euler",
                     options={"step_size": 1 / n})
        value = float(sol[-1])
        assert abs(value - 1.1) < 1e-13
        rows.append({"steps": n, "learned_field_exact_endpoint": 1.1, "numerical_endpoint": value,
                     "true_field_endpoint": 1.0, "target_error": abs(value - 1)})
    return rows


guide = ".references/multimodal-flow/primary-v1/repo/flow_matching/"
ns = {"torch": torch, "nn": torch.nn, "ABC": abc.ABC, "abstractmethod": abc.abstractmethod, "odeint": odeint}
extract(guide + "solver/solver.py", ["Solver"], ns)
extract(guide + "utils/utils.py", ["gradient"], ns)
extract(guide + "solver/ode_solver.py", ["ODESolver"], ns)
GuideSolver = ns["ODESolver"]


@case("Guide_wrapper_grid_and_return_contract")
def _():
    calls = []
    def velocity(x, t):
        calls.append(float(t))
        return x
    solver = GuideSolver(velocity)
    out = solver.sample(tensor([[1., 2.], [3., 4.]]), step_size=0.1, method="midpoint",
                        time_grid=torch.linspace(0, 1, 11, dtype=DTYPE), return_intermediates=True)
    assert out.shape == (11, 2, 2) and len(calls) == 20 and not out.requires_grad
    return {"output_shape": list(out.shape), "calls": len(calls), "returned_requires_grad": out.requires_grad}


@case("Guide_reverse_likelihood_matches_analytic_linear_flow")
def _():
    rates = tensor([0.2, -0.1])
    origin = tensor([[1., -2.], [0., 1.], [2., 0.5]])
    target = origin * rates.exp()
    def log_p0(x):
        return -0.5 * (x.square() + math.log(2 * math.pi)).sum(-1)
    solver = GuideSolver(lambda x, t: x * rates)
    source, actual = solver.compute_likelihood(target, log_p0=log_p0, step_size=0.05, method="midpoint", exact_divergence=True)
    expected = log_p0(origin) - rates.sum()
    error = float((actual - expected).abs().max())
    assert actual.shape == (3,) and error < 1e-4
    assert float((source - origin).abs().max()) < 1e-4
    return {"source": source.tolist(), "actual_log_density": actual.tolist(), "analytic_log_density": expected.tolist(),
            "maximum_error": error, "target_dimension": 2, "batch": 3,
            "autograd_for_spatial_divergence": True, "optimizer_updates": 0}


@case("likelihood_source_log_density_requires_joint_reduction")
def _():
    x = tensor([[1, -2], [0, 1], [2, 0.5]])
    pointwise = torch.distributions.Normal(torch.zeros(2, dtype=DTYPE), torch.ones(2, dtype=DTYPE)).log_prob(x)
    logdet = tensor([0.1, 0.1, 0.1])
    expected_failure = None
    try:
        _ = pointwise + logdet
    except RuntimeError as exc:
        expected_failure = str(exc)
    joint = pointwise.sum(-1)
    assert pointwise.shape == (3, 2) and joint.shape == (3,) and expected_failure
    return {"per_coordinate_shape": list(pointwise.shape), "joint_shape": list(joint.shape),
            "unreduced_broadcast_error": expected_failure, "joint_log_density": joint.tolist()}


@case("Hutchinson_vector_trace_and_exponentiation_bias")
def _():
    matrix = tensor([[0.2, 0.4], [0.7, -0.1]])
    x = tensor([[1., 2.]]).requires_grad_()
    estimates = []
    for signs in itertools.product([-1., 1.], repeat=2):
        z = tensor([signs])
        velocity = x @ matrix.T
        vjp = torch.autograd.grad((velocity * z).sum(), x)[0]
        estimates.append(float((vjp * z).sum()))
    mean = sum(estimates) / 4
    mean_exp = sum(math.exp(-v) for v in estimates) / 4
    assert abs(mean - float(matrix.trace())) < 1e-13 and mean_exp > math.exp(-mean)
    return {"four_Rademacher_probes": estimates, "mean_trace": mean,
            "exact_trace": float(matrix.trace()), "mean_exp_negative_trace": mean_exp,
            "exp_negative_mean_trace": math.exp(-mean), "unbiased_density_claimed": False}


@case("Guide_exact_divergence_image_shape_limit")
def _():
    solver = GuideSolver(lambda x, t: 0.2 * x)
    x = torch.ones((3, 1, 2, 2), dtype=DTYPE)
    logp = lambda z: -0.5 * (z.square() + math.log(2 * math.pi)).flatten(1).sum(-1)
    failure = None
    try:
        solver.compute_likelihood(x, log_p0=logp, step_size=1.0, exact_divergence=True)
    except IndexError as exc:
        failure = str(exc)
    assert failure
    torch.manual_seed(111)
    source, density = solver.compute_likelihood(x, log_p0=logp, step_size=0.05, method="midpoint", exact_divergence=False)
    expected = logp(x * math.exp(-0.2)) - 0.8
    assert density.shape == (3,) and float((density - expected).abs().max()) < 1e-4
    return {"shape": list(x.shape), "expected_exact_branch_IndexError": failure,
            "Hutchinson_shape": list(density.shape), "Hutchinson_error": float((density - expected).abs().max()),
            "source_modified": False}


sd3 = BASE + "sd3-ref/"
sdns = {"torch": torch, "math": math}
extract(sd3 + "sd3_impls.py", ["ModelSamplingDiscreteFlow", "CFGDenoiser", "SD3LatentFormat", "append_dims", "to_d"], sdns)
extract(sd3 + "sd3_impls.py", ["sample_euler"], sdns, strip_cuda_autocast=True)
extract(sd3 + "sd3_infer.py", ["get_sigmas"], sdns, parent="SD3Inferencer")


@case("SD3_schedule_actual_endpoint_and_noninverse_labels")
def _():
    sampler = sdns["ModelSamplingDiscreteFlow"](shift=3.0)
    grid = sdns["get_sigmas"](None, sampler, 4)
    label = float(sampler.timestep(sampler.sigma(tensor(250))))
    assert len(grid) == 5 and float(grid[0]) == 1 and float(grid[-1]) == 0
    assert abs(float(grid[-2]) - 1 / 112) < 1e-8 and label == 500
    return {"steps": 4, "grid": grid.tolist(), "buffer_sigma_min": float(sampler.sigma_min),
            "last_positive_sigma_expected": 1 / 112, "timestep_of_sigma_250": label,
            "timestep_is_inverse_of_shifted_sigma": False}


@case("SD3_CFG_denoised_wrapper_and_Euler_calls")
def _():
    sampler = sdns["ModelSamplingDiscreteFlow"](shift=3.0)
    grid = sdns["get_sigmas"](None, sampler, 4).to(DTYPE)
    rows = []
    for scale in (0., 1., 5.):
        class AnalyticDenoised:
            def __init__(self):
                self.calls = self.samples = 0
                self.times = []
            def apply_model(self, x, sigma, c_crossattn, y):
                self.calls += 1
                self.samples += len(x)
                self.times.extend(sigma.tolist())
                velocity = 0.2 * x + y
                return sampler.calculate_denoised(sigma, velocity, x)
        model = AnalyticDenoised()
        wrapped = sdns["CFGDenoiser"](model)
        initial = tensor([[1., -2.]])
        pos = {"c_crossattn": tensor([[0]]), "y": tensor([[2]])}
        neg = {"c_crossattn": tensor([[0]]), "y": tensor([[-1]])}
        actual = sdns["sample_euler"](wrapped, initial.clone(), grid,
                                     {"cond": pos, "uncond": neg, "cond_scale": scale})
        direct = initial.clone()
        for start, end in zip(grid[:-1], grid[1:]):
            direct += (0.2 * direct + (-1 + 3 * scale)) * (end - start)
        assert torch.allclose(actual, direct, atol=1e-12, rtol=0)
        assert model.calls == 4 and model.samples == 8 and min(model.times) > 0
        rows.append({"cfg_scale": scale, "calls": model.calls, "branch_samples": model.samples,
                     "minimum_queried_sigma": min(model.times), "endpoint": actual.tolist(),
                     "matches_direct_velocity_Euler": True})
    return {"rows": rows, "neural_model_loaded": False, "sampler_adaptation": "CUDA autocast decorator removed for CPU FP64 only"}


@case("SD3_latent_scale_shift_roundtrip")
def _():
    fmt = sdns["SD3LatentFormat"]()
    raw = tensor([-2., 0., 0.0609, 1., 3.])
    flow = fmt.process_in(raw)
    restored = fmt.process_out(flow)
    assert torch.allclose(restored, raw, atol=1e-14, rtol=0)
    return {"raw": raw.tolist(), "flow": flow.tolist(), "restored": restored.tolist(),
            "VAE_executed": False, "process_out_location": "before decoder in the actual entry point"}


@case("SD3_time_density_and_resolution_shift_algebra")
def _():
    logits = [-2., -1., 0., 1., 2.]
    sigmoid = lambda u: 1 / (1 + math.exp(-u))
    times = [sigmoid(u) for u in logits]
    assert all(abs(sigmoid(-u) - (1 - sigmoid(u))) < 1e-15 for u in logits)
    mode = lambda u, s: 1 - u - s * (math.cos(math.pi * u / 2) ** 2 - 1 + u)
    mode_values = [mode(i / 4, 1.) for i in range(5)]
    assert mode_values[0] == 1 and abs(mode_values[-1]) < 1e-15
    assert all(x > y for x, y in zip(mode_values[:-1], mode_values[1:]))
    n, m, t = 256 ** 2, 768 ** 2, 0.2
    alpha = math.sqrt(m / n)
    shifted = alpha * t / (1 + (alpha - 1) * t)
    before = t / (1 - t) / math.sqrt(n)
    after = shifted / (1 - shifted) / math.sqrt(m)
    logsnr = lambda z: 2 * math.log((1 - z) / z)
    assert abs(before - after) < 1e-15
    assert abs(logsnr(shifted) - logsnr(t) + 2 * math.log(alpha)) < 1e-14
    return {"logits": logits, "data_to_noise_times": times, "noise_to_data_times": [1 - t for t in times],
            "mode_s1_at_quarters": mode_values, "constant_image_shift": shifted,
            "uncertainty_before": before, "uncertainty_after": after,
            "natural_image_optimum_proved": False}


@case("SD3_text_image_shapes_dropout_and_cache_budget")
def _():
    rows = []
    for pixels in (256, 512, 1024):
        latent_side = pixels // 8
        image_tokens = (latent_side // 2) ** 2
        joint = image_tokens + 154
        rows.append({"image_side": pixels, "latent_shape": [16, latent_side, latent_side],
                     "image_tokens": image_tokens, "joint_tokens": joint, "attention_pairs_per_head": joint * joint})
    assert [r["image_tokens"] for r in rows] == [256, 1024, 4096]
    assert rows[-1]["attention_pairs_per_head"] == 18062500
    raw_text_fp16 = (77 * (768 + 1280) + 77 * 4096) * 2
    padded_text_fp16 = 154 * 4096 * 2
    assert raw_text_fp16 == 946176 and padded_text_fp16 == 1261568
    return {"shapes": rows, "CLIP_pooled_width": 2048, "CLIP_context": [77, 2048],
            "T5_context": [77, 4096], "joint_context": [154, 4096],
            "all_three_dropped_p0464": 0.464 ** 3, "all_three_dropped_p0463": 0.463 ** 3,
            "unconditional_probability_approximately": 0.1,
            "raw_context_bytes_fp16": raw_text_fp16, "padded_context_bytes_fp16": padded_text_fp16,
            "excludes_pooled_and_metadata": True, "measured_GPU_memory": None}


report = {"created_at": datetime.now(timezone.utc).isoformat(),
          "scope": "CPU fixed tensors, analytic fields and selected source wrappers; no learned weights or training",
          "python": platform.python_version(), "torch": torch.__version__, "torchdiffeq": torchdiffeq.__version__,
          "torchdiffeq_commit": "657943acefa826ef04c025ebeb1ff5e9d60dc268", "device": "cpu", "dtype": "float64 except documented source constants",
          "script": identity("labs/111-flow-matching/a_solvers_sd3.py"), "inputs": inputs, "source_extractions": EXTRACTIONS,
          "cases": CASES, "passed": sum(x["passed"] for x in CASES), "total": len(CASES),
          "learned_model_runs": 0, "optimizer_updates": 0, "GPU_used": False, "network_calls": 0,
          "global_packages_installed": False, "old_checks_rerun": False}
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"report": OUT.relative_to(ROOT).as_posix(), "passed": report["passed"], "total": report["total"],
                  "failures": [{"name": x["name"], "message": x.get("message")} for x in CASES if not x["passed"]]}))
assert report["passed"] == report["total"], "Inspect retained failure; do not overwrite or rerun all cases."
