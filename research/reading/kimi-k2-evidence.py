"""Original CPU arithmetic for the bounded K2/Muon reading pack.

No upstream code is imported. No model, data, network, GPU or timing benchmark.
Float64 is deliberately used to inspect algebra, not emulate bf16 NS kernels.
Run from repository root with .venv/Scripts/python.exe and optional --output.
"""

import argparse
import json
import math
import platform
from pathlib import Path

import torch


def polar(matrix):
    """Partial polar factor: zero singular values map to zero, not to one."""
    u, singular, vh = torch.linalg.svd(matrix, full_matrices=False)
    return (u * (singular > 1e-12).to(matrix.dtype)) @ vh


def ns_float64(matrix, steps=5, eps=1e-12):
    x = matrix / (torch.linalg.vector_norm(matrix) + eps)
    for _ in range(steps):
        gram = x @ x.T
        x = 3.4445 * x - 4.775 * gram @ x + 2.0315 * gram @ gram @ x
    return x


def rms(matrix):
    return torch.sqrt(torch.mean(matrix.square()))


def run():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.set_default_dtype(torch.float64)
    checks = []

    def close(name, actual, expected, atol=1e-10):
        a, b = torch.as_tensor(actual), torch.as_tensor(expected)
        err = float(torch.max(torch.abs(a - b)))
        assert err <= atol, (name, err, atol)
        checks.append({"name": name, "max_abs_error": err, "atol": atol})

    def require(name, value):
        assert bool(value), name
        checks.append({"name": name, "passed": True})

    # Analytic diagonal singular values provide an independent SVD oracle.
    tall = torch.tensor([[4.0, 0.0], [0.0, 0.2], [0.0, 0.0], [0.0, 0.0]])
    tall_polar = polar(tall)
    analytic = torch.tensor([[1.0, 0.0], [0.0, 1.0], [0.0, 0.0], [0.0, 0.0]])
    close("full_rank_tall_polar_known_by_hand", tall_polar, analytic)
    close("tall_columns_orthonormal", tall_polar.T @ tall_polar, torch.eye(2))
    require("tall_rows_cannot_all_be_orthonormal", not torch.allclose(tall_polar @ tall_polar.T, torch.eye(4)))
    close("wide_rows_orthonormal", polar(tall.T) @ polar(tall.T).T, torch.eye(2))
    close("full_rank_polar_RMS_is_inverse_sqrt_max_dimension", rms(tall_polar), 0.5)
    close("moonlight_shape_scaling_gives_RMS_point2", rms(0.2 * math.sqrt(4) * tall_polar), 0.2)
    after_weight = tall - 0.1 * 0.2 * math.sqrt(4) * tall_polar
    require("Muon_does_not_orthogonalize_parameter_itself", not torch.allclose(after_weight.T @ after_weight, torch.eye(2)))

    x0_singular = torch.tensor([4.0, 0.2]) / (math.sqrt(16.04) + 1e-12)
    mapped = 3.4445 * x0_singular - 4.775 * x0_singular**3 + 2.0315 * x0_singular**5
    analytic_step = torch.zeros_like(tall)
    analytic_step[0, 0], analytic_step[1, 1] = mapped[0], mapped[1]
    close("one_NS_matrix_step_matches_scalar_polynomial", ns_float64(tall, 1), analytic_step)
    finite = ns_float64(tall)
    finite_singular = torch.linalg.svdvals(finite)
    require("five_NS_steps_are_not_exact_polar", float(torch.max(torch.abs(finite_singular - 1))) > 0.05)
    rank_one = torch.diag(torch.tensor([1.0, 0.0]))
    close("zero_singular_direction_stays_zero_in_NS", ns_float64(rank_one)[1], torch.zeros(2))
    close("zero_matrix_stays_zero", ns_float64(torch.zeros(2, 2)), torch.zeros(2, 2))
    close("rank_deficient_partial_polar_RMS", rms(polar(rank_one)), 0.5)
    require("rank_deficient_shape_scaling_need_not_give_RMS_point2", abs(float(rms(0.2 * math.sqrt(2) * polar(rank_one))) - 0.2) > 0.05)
    close("positive_rescaling_leaves_exact_polar_direction", polar(17 * tall), tall_polar)

    # Adam first step with bias correction; this isn't an Adam training benchmark.
    grad = torch.tensor([[4.0, 1.0], [0.1, 2.0]])
    first_m = (1 - 0.9) * grad
    first_v = (1 - 0.999) * grad.square()
    adam_first = (first_m / (1 - 0.9)) / (torch.sqrt(first_v / (1 - 0.999)) + 1e-8)
    close("Adam_first_step_bias_correction_formula", adam_first, grad / (grad.abs() + 1e-8))
    close("positive_Adam_first_step_near_sign_matrix", adam_first, torch.ones(2, 2), atol=1.1e-7)
    muon_direction = polar(grad)
    require("Muon_polar_can_have_negative_entry_for_positive_gradient", float(muon_direction[1, 0]) < 0)
    adam_equal_rms = 0.2 * adam_first / rms(adam_first)
    muon_equal_rms = 0.2 * muon_direction / rms(muon_direction)
    close("Adam_comparison_RMS", rms(adam_equal_rms), 0.2)
    close("Muon_comparison_RMS", rms(muon_equal_rms), 0.2)
    require("equal_RMS_does_not_mean_equal_direction", float(torch.linalg.vector_norm(adam_equal_rms - muon_equal_rms)) > 0.1)

    # Tiny two-head MLA score. Content Q/K are per head; positional K is shared.
    qc = torch.tensor([20.0, 2.0])
    kc = torch.tensor([20.0, 3.0])
    qr = torch.tensor([10.0, 1.0])
    kr = torch.tensor(4.0)
    threshold = 100.0
    scores = (qc * kc + qr * kr) / math.sqrt(2)
    gamma = torch.minimum(torch.ones(2), threshold / scores)
    qc_new, kc_new = gamma.sqrt() * qc, gamma.sqrt() * kc
    qr_new = gamma * qr
    clipped_scores = (qc_new * kc_new + qr_new * kr) / math.sqrt(2)
    close("QKClip_scales_both_MLA_score_parts_by_gamma", clipped_scores, gamma * scores)
    close("triggered_head_hits_threshold_for_same_projection_and_input", clipped_scores[0], threshold)
    close("untriggered_head_is_unchanged", clipped_scores[1], scores[1])
    wrong_shared_key = gamma[0] * kr
    wrong_scores = (qc_new * kc_new + qr_new * wrong_shared_key) / math.sqrt(2)
    require("scaling_shared_rotary_key_also_changes_other_head", abs(float(wrong_scores[1] - scores[1])) > 1)
    changed_input_scores = ((2 * qc_new) * (2 * kc_new) + (2 * qr_new) * (2 * kr)) / math.sqrt(2)
    close("doubling_both_inputs_quadruples_score", changed_input_scores, 4 * clipped_scores)
    require("future_input_need_not_satisfy_old_threshold", float(changed_input_scores[0]) > threshold)

    a = torch.diag(torch.tensor([1.0, 0.0]))
    b = torch.diag(torch.tensor([0.0, 1.0]))
    norm_product = float(torch.linalg.matrix_norm(a @ b.T, ord=2))
    product_norms = float(torch.linalg.matrix_norm(a, ord=2) * torch.linalg.matrix_norm(b, ord=2))
    close("unaligned_QK_product_has_zero_norm", norm_product, 0.0)
    close("individual_QK_norms_still_one", product_norms, 1.0)
    close("aligned_case_can_attain_squared_norm", torch.linalg.matrix_norm(2 * a @ (2 * a).T, ord=2), 4.0)

    # K2 p13: one fixed empirical pair, no resampling; rewards/old policy detached.
    old_prob = torch.tensor([0.4, 0.6])
    reward = torch.tensor([1.0, 0.0])
    tau = 0.2
    logits = old_prob.log().detach().requires_grad_()
    advantage = reward - reward.mean()

    def fixed_pair_loss(z):
        residual = advantage - tau * (torch.log_softmax(z, dim=0) - old_prob.log())
        return residual.square().mean()

    before = fixed_pair_loss(logits)
    before.backward()
    close("K2_squared_objective_initial_loss_by_hand", before.detach(), 0.25)
    close("K2_squared_objective_initial_gradient_by_hand", logits.grad, torch.tensor([-0.1, 0.1]))
    step_size = 0.1
    new_logits = logits.detach() - step_size * logits.grad
    new_prob = torch.softmax(new_logits, dim=0)
    after = fixed_pair_loss(new_logits)
    require("fixed_pair_gradient_step_increases_rewarded_probability", float(new_prob[0]) > 0.4)
    require("fixed_pair_gradient_step_decreases_this_objective", float(after) < float(before.detach()))

    # Ideal storage arithmetic only: not the full per-device training footprint.
    total_params, model_parallel_size = 1_043_000_000_000, 256
    weight_bytes = total_params * 2
    gradient_bytes = total_params * 4
    total_state_bytes = weight_bytes + gradient_bytes
    require("full_weight_storage_larger_than_active_parameter_estimate", weight_bytes > 32_600_000_000 * 2 * 30)
    close("BF16_weights_plus_FP32_gradients_decimal_TB", total_state_bytes / 1e12, 6.258)
    close("ideal_256_way_partition_decimal_GB", total_state_bytes / model_parallel_size / 1e9, 24.4453125)

    return {
        "scope": "Original fixed-matrix CPU arithmetic; no full model, training benchmark or upstream execution.",
        "runtime": {"python": platform.python_version(), "torch": torch.__version__, "device": "cpu", "dtype": "float64", "threads": 1},
        "checks_passed": len(checks),
        "checks": checks,
        "results": {
            "tall_shape": list(tall.shape), "tall_polar_RMS": float(rms(tall_polar)),
            "five_step_NS_singular_values": finite_singular.tolist(),
            "five_step_NS_scaled_RMS": float(rms(0.2 * math.sqrt(4) * finite)),
            "rank_deficient_scaled_RMS": float(rms(0.2 * math.sqrt(2) * polar(rank_one))),
            "Adam_first_update": adam_first.tolist(), "Muon_exact_polar": muon_direction.tolist(),
            "equal_RMS_direction_distance": float(torch.linalg.vector_norm(adam_equal_rms - muon_equal_rms)),
            "QK_original_scores": scores.tolist(), "QK_gamma": gamma.tolist(),
            "QK_same_input_after_scaling": clipped_scores.tolist(), "QK_changed_input_scores": changed_input_scores.tolist(),
            "spectral_product_counterexample": {"product_norm": norm_product, "product_of_norms": product_norms},
            "RL_fixed_pair": {"old_prob": old_prob.tolist(), "reward": reward.tolist(), "tau": tau, "learning_rate": step_size, "initial_loss": float(before.detach()), "gradient": logits.grad.tolist(), "new_prob": new_prob.tolist(), "new_loss": float(after)},
            "ideal_storage": {"total_parameters": total_params, "BF16_weight_decimal_TB": weight_bytes / 1e12, "weight_and_gradient_decimal_TB": total_state_bytes / 1e12, "ideal_256_way_GB": total_state_bytes / model_parallel_size / 1e9, "ideal_256_way_GiB": total_state_bytes / model_parallel_size / 2**30},
        },
        "limits": [
            "NS uses float64 and eps=1e-12; official implementation uses bf16 and a different eps.",
            "Exact polar tests distinguish full rank from partial rank; this is not a speed comparison.",
            "QKClip equality holds for the fixed same projections and inputs; K2 uses a forward statistic before an optimizer update.",
            "The RL pair is explicitly constructed and held fixed; the step is plain gradient descent for illustration, not K2's Muon training.",
            "Ideal storage excludes optimizer state, activations, padding, replication, KV cache and implementation imbalance; 256 is a model-parallel group, not asserted total cluster size.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run()
    serialized = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(serialized, encoding="utf-8")
        print(f"{result['checks_passed']} checks passed; output: {args.output}")
    else:
        print(serialized, end="")
