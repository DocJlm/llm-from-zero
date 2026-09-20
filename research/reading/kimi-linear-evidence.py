"""Original float64 CPU arithmetic for the Kimi Linear research notes.

No upstream code import, model weights, training run or GPU kernel execution.
The deliberately small Gamma-ratio chunk formula is not production-stable.
Run from repository root: .venv/Scripts/python.exe research/reading/kimi-linear-evidence.py
"""

import json
import math
import platform
from pathlib import Path

import torch
import torch.nn.functional as F


DTYPE = torch.float64
ATOL = 2e-12


def tensor(data):
    return torch.tensor(data, dtype=DTYPE, device="cpu")


def delta_recurrent(q, k, v, alpha, beta, state):
    """q already includes any requested query scale; all tensors are one head."""
    state = state.clone()
    outputs = []
    for qr, kr, vr, ar, br in zip(q, k, v, alpha, beta):
        decayed = ar[:, None] * state
        error = vr - kr @ decayed
        state = decayed + br * torch.outer(kr, error)
        outputs.append(qr @ state)
    return torch.stack(outputs), state


def transition_recurrent(q, k, v, alpha, beta, state):
    """Independent explicit transition matrices, not error updates."""
    state = state.clone()
    outputs = []
    identity = torch.eye(k.shape[1], dtype=DTYPE)
    for t in range(k.shape[0]):
        transition = (identity - beta[t] * torch.outer(k[t], k[t])) @ torch.diag(alpha[t])
        state = transition @ state + beta[t] * torch.outer(k[t], v[t])
        outputs.append(state.T @ q[t])
    return torch.stack(outputs), state


def ut_chunk(q, k, v, alpha, beta, state):
    """One chunk using a triangular linear solve; no recurrent token update."""
    gamma = alpha.cumprod(dim=0)
    plus, minus = gamma * k, k / gamma
    diagonal_beta = torch.diag(beta)
    lower = torch.tril(diagonal_beta @ plus @ minus.T, diagonal=-1)
    mixing = torch.linalg.solve_triangular(
        torch.eye(k.shape[0], dtype=DTYPE) + lower,
        diagonal_beta,
        upper=False,
        unitriangular=True,
    )
    w, u = mixing @ plus, mixing @ v
    pseudo_value = u - w @ state
    outputs = (gamma * q) @ state + torch.tril((gamma * q) @ minus.T) @ pseudo_value
    final = gamma[-1, :, None] * state + ((gamma[-1] / gamma) * k).T @ pseudo_value
    return outputs, final


def ut_sequence(q, k, v, alpha, beta, state, chunk_size):
    parts = []
    state = state.clone()
    for start in range(0, k.shape[0], chunk_size):
        stop = start + chunk_size
        out, state = ut_chunk(q[start:stop], k[start:stop], v[start:stop],
                              alpha[start:stop], beta[start:stop], state)
        parts.append(out)
    return torch.cat(parts), state


def max_error(a, b):
    return float((a - b).abs().max())


def run():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    k = F.normalize(tensor([[1, 2], [-2, 1], [3, -1], [1, 1], [-1, -2], [2, 3]]), dim=-1)
    q = F.normalize(tensor([[2, 1], [1, -1], [-2, 3], [4, 1], [1, -3], [2, 2]]), dim=-1)
    # Match the reference's explicit query scale without folding it into keys.
    q = q / math.sqrt(2)
    v = tensor([[1, 0, -1], [2, -2, 1], [-1, 3, 2], [0.5, 1, -3], [2, 0.5, 1], [-1, 2, 0]])
    alpha = tensor([[.8, .6], [.7, .9], [.9, .5], [.6, .8], [.75, .95], [.85, .7]])
    beta = tensor([.2, .8, .5, .9, .4, .7])
    initial = tensor([[.5, -1, 2], [1.5, .25, -2]])
    report = {
        "scope": "Original small CPU arithmetic only; no upstream execution, model inference, GPU or weight training.",
        "environment": {"python": platform.python_version(), "torch": torch.__version__,
                        "device": "cpu", "dtype": "float64", "threads": 1,
                        "deterministic_algorithms": True},
        "inputs": {"T": 6, "dk": 2, "dv": 3, "q_scale": 1 / math.sqrt(2),
                   "q": q.tolist(), "k": k.tolist(), "v": v.tolist(),
                   "alpha": alpha.tolist(), "beta": beta.tolist(), "initial_state": initial.tolist()},
        "tolerance_absolute": ATOL,
        "checks": [],
    }

    def close(name, actual, expected):
        error = max_error(actual, expected)
        assert error <= ATOL, (name, error)
        report["checks"].append({"name": name, "max_abs_error": error, "passed": True})

    def condition(name, passed, **evidence):
        assert bool(passed), (name, evidence)
        report["checks"].append({"name": name, "passed": True, **evidence})

    out, final = delta_recurrent(q, k, v, alpha, beta, initial)
    matrix_out, matrix_final = transition_recurrent(q, k, v, alpha, beta, initial)
    close("error update equals explicit transition: outputs", out, matrix_out)
    close("error update equals explicit transition: final state", final, matrix_final)
    report["recurrence_result"] = {"outputs": out.tolist(), "final_state": final.tolist()}
    for size in [1, 2, 3, 4, 6]:
        chunk_out, chunk_final = ut_sequence(q, k, v, alpha, beta, initial, size)
        close(f"UT chunks of {size}: outputs", chunk_out, out)
        close(f"UT chunks of {size}: final state", chunk_final, final)

    first, carried = delta_recurrent(q[:3], k[:3], v[:3], alpha[:3], beta[:3], initial)
    rest, resumed = delta_recurrent(q[3:], k[3:], v[3:], alpha[3:], beta[3:], carried)
    close("continuation preserves outputs", torch.cat((first, rest)), out)
    close("continuation preserves final state", resumed, final)
    changed_v = v.clone()
    changed_v[3:] += tensor([5, -7, 11])
    changed_q = q.clone()
    changed_q[3:] *= -1
    future_out, _ = ut_chunk(changed_q, k, changed_v, alpha, beta, initial)
    close("chunk causality: future q/value do not alter first three outputs", future_out[:3], out[:3])
    condition("causality test is nonvacuous", max_error(future_out[3:], out[3:]) > .1,
              later_output_difference=max_error(future_out[3:], out[3:]))

    # Independent scalar-alpha GDN formula; it must agree only when D is scalar.
    scalar = tensor([.7, .8, .6, .9, .75, .85])
    _, scalar_final = delta_recurrent(q, k, v, scalar[:, None].expand(-1, 2), beta, initial)
    gdn_state = initial.clone()
    for t in range(6):
        gdn_state = scalar[t] * (gdn_state - beta[t] * torch.outer(k[t], k[t] @ gdn_state)) + beta[t] * torch.outer(k[t], v[t])
    close("channel gate collapses to GDN for scalar alpha", scalar_final, gdn_state)
    _, decay_only = delta_recurrent(q, k, v, alpha, torch.zeros_like(beta), initial)
    close("beta zero means pure decay", decay_only, alpha.prod(dim=0)[:, None] * initial)

    unit_key = tensor([1., 1.]) / math.sqrt(2)
    orthogonal_key = tensor([1., -1.]) / math.sqrt(2)
    s0 = tensor([[1., 2.], [3., 4.]])
    target = tensor([2., -1.])
    a = tensor([.5, .8])
    b = tensor(.6)
    _, exact_write = delta_recurrent(unit_key[None], unit_key[None], target[None],
                                     torch.ones((1, 2), dtype=DTYPE), tensor([1.]), s0)
    close("unit key beta=1 writes the requested association", unit_key @ exact_write, target)
    close("rank-one update preserves the orthogonal association", orthogonal_key @ exact_write, orthogonal_key @ s0)

    # Verify the fast-state gradient independently by autograd, after decay.
    decayed = (a[:, None] * s0).requires_grad_()
    loss = .5 * ((decayed.T @ unit_key - target) ** 2).sum()
    gradient, = torch.autograd.grad(loss, decayed)
    expected_grad = torch.outer(unit_key, decayed.detach().T @ unit_key - target)
    close("reconstruction gradient", gradient, expected_grad)
    sgd_state = decayed.detach() - b * gradient
    _, recurrent_state = delta_recurrent(unit_key[None], unit_key[None], target[None],
                                         a[None], b[None], s0)
    close("one fast-state SGD step equals KDA correction", sgd_state, recurrent_state)
    after_loss = .5 * ((sgd_state.T @ unit_key - target) ** 2).sum()
    condition("example fast-state reconstruction loss decreases", after_loss < loss,
              before_loss=float(loss.detach()), after_loss=float(after_loss))

    projection = torch.eye(2, dtype=DTYPE) - b * torch.outer(unit_key, unit_key)
    correct_transition = projection @ torch.diag(a)
    swapped_transition = torch.diag(a) @ projection
    correct_state = correct_transition @ s0 + b * torch.outer(unit_key, target)
    swapped_state = swapped_transition @ s0 + b * torch.outer(unit_key, target)
    order_error = max_error(correct_state, swapped_state)
    condition("non-scalar decay and delta projection do not commute", order_error > .1,
              state_max_abs_difference=order_error)
    close("scalar decay commute control", projection @ (.7 * torch.eye(2, dtype=DTYPE)),
          (.7 * torch.eye(2, dtype=DTYPE)) @ projection)

    # Literal inclusive gamma_{1->1}=alpha changes the one-step WY term wrongly.
    w1 = b * a * unit_key
    correct_wy = torch.diag(a) - torch.outer(unit_key, w1)
    inclusive_wy = torch.diag(a) - torch.diag(a) @ torch.outer(unit_key, w1)
    close("exclusive-write endpoint gives correct one-step WY transition", correct_wy, correct_transition)
    endpoint_error = max_error(inclusive_wy, correct_transition)
    condition("inclusive-write endpoint is a counterexample", endpoint_error > .05,
              transition_max_abs_difference=endpoint_error)
    report["counterexamples"] = {"s0": s0.tolist(), "key": unit_key.tolist(), "alpha": a.tolist(),
                               "beta": float(b), "value": target.tolist(),
                               "correct_state": correct_state.tolist(), "swapped_state": swapped_state.tolist(),
                               "correct_transition": correct_transition.tolist(), "inclusive_wy_transition": inclusive_wy.tolist()}

    log_decay = -torch.exp(tensor([0., 0.])) * F.softplus(tensor([0., 100.]), threshold=20.)
    condition("original gate is not bounded below by softplus threshold", float(log_decay[1]) < -20,
              log_decay=log_decay.tolist(), alpha=log_decay.exp().tolist())
    gamma = alpha.cumprod(dim=0)
    ratio = gamma[5] / gamma[2]
    log_ratio = (alpha[3:6].log().sum(dim=0)).exp()
    close("moderate Gamma ratios equal log differences", ratio, log_ratio)
    extreme = tensor([-1000., -1001.])
    unstable_ratio = extreme.exp()[1] / extreme.exp()[0]
    stable_ratio = (extreme[1] - extreme[0]).exp()
    condition("naive cumulative products can underflow to 0/0", torch.isnan(unstable_ratio),
              naive_ratio_is_nan=True, log_difference_result=float(stable_ratio),
              scope="Illustration only, not a complete kernel numerical stability test.")

    # Conditional arithmetic, deliberately not a released-model configuration.
    rows = []
    state_bytes = 128 * 128 * 4
    for length in [4096, 1_048_576]:
        full_mla = 4 * length * 512 * 2
        kda = 3 * 16 * state_bytes
        hybrid = length * 512 * 2 + kda
        rows.append({"tokens": length, "four_layer_full_mla_bytes": full_mla,
                     "three_kda_one_mla_bytes": hybrid, "kda_state_bytes": kda,
                     "cache_saved_fraction": 1 - hybrid / full_mla})
    core_linear_coefficient = 6 * 128 ** 2 + 3 * 64 * 128 + 64 ** 2
    crossover = core_linear_coefficient / (2 * 128)
    condition("conditional cache arithmetic", rows[0]["cache_saved_fraction"] == .5625
              and rows[1]["cache_saved_fraction"] == .749267578125,
              state_bytes_per_head=state_bytes)
    condition("paper core-only FLOPs arithmetic", core_linear_coefficient == 126976 and crossover == 496,
              linear_coefficient=core_linear_coefficient, equality_token_length=crossover)
    report["resource_arithmetic"] = {
        "hypothesis_not_model_config": {"layers": 4, "kda_layers": 3, "mla_layers": 1,
            "kda_heads_per_layer": 16, "key_dim": 128, "value_dim": 128,
            "state_bytes_per_element": 4, "mla_compressed_cache_elements_per_token": 512,
            "mla_cache_bytes_per_element": 2},
        "excluded": ["weights", "convolution cache", "other cache", "temporary buffers", "allocator overhead"],
        "state_bytes_per_head": state_bytes, "cache_rows": rows,
        "attention_core_only": {"chunk": 64, "head_dimension": 128,
            "kda_flops_expression": "126976*T", "full_attention_flops_expression": "256*T*T",
            "algebraic_equal_T": crossover,
            "warning": "Not measured speed or whole-model/training FLOPs. A 3:1 hybrid retains a quadratic term."},
    }
    report["passed_check_count"] = len(report["checks"])
    report["all_passed"] = True
    return report


if __name__ == "__main__":
    result = run()
    destination = Path(__file__).with_suffix(".json")
    destination.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"all_passed": result["all_passed"], "checks": result["passed_check_count"],
                      "output": destination.as_posix()}, ensure_ascii=False))
