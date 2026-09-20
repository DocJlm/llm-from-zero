"""Run tiny deterministic mechanism comparisons; never train a language model."""
import argparse
import json
import math
from pathlib import Path
import platform
import torch
import torch.nn.functional as F
from common import clone_parameters, gradient_error, gradients, load_config, plain, setup, source_hashes, tensor
import moe
import mtp
import scalar_oracle as oracle


def moe_report(config):
    initial = moe.make_parameters(config)
    saved = {"parameters": plain(initial), "parameter_count_excluding_input": sum(v.numel() for k, v in initial.items() if k != "x"), "cases": {}}
    for name, k, normalize, capacity in [("top1_raw", 1, False, None), ("top2_raw", 2, False, None),
                                         ("top2_renormalized", 2, True, None), ("top1_capacity2", 1, False, 2)]:
        p = clone_parameters(initial)
        y, route = moe.forward(p, k, normalize, capacity)
        loss = moe.primary_loss(y)
        g = gradients(loss, p)
        dense_p = clone_parameters(initial)
        dense, _ = moe.forward(dense_p, k, normalize, capacity, dense=True)
        dense_g = gradients(moe.primary_loss(dense), dense_p)
        scalar = oracle.moe_forward(plain(initial), k, normalize, capacity)
        difference = []
        region = oracle.moe_region_signature(plain(initial), k)
        def evaluate_without_crossing(q):
            if oracle.moe_region_signature(q, k) != region:
                raise ValueError("Difference probe crosses a routing/ReLU boundary")
            return oracle.moe_loss(q, k=k, normalize=normalize, capacity=capacity)
        # All136 input+parameter coordinates, independent stdlib scalar objective.
        for key, value in plain(initial).items():
            for indices, _ in oracle.leaves(value):
                numerical = oracle.finite_difference(plain(initial), key, indices,
                    evaluate_without_crossing, 1e-5)
                exact = float(g[key][indices])
                difference.append(abs(numerical - exact))
        saved["cases"][name] = plain({"k": k, "normalize": normalize, "capacity": capacity,
            "output": y, "loss": loss, "loss_denominator": y.numel(), "route": route,
            "gradients": g, "dense_gradients": dense_g,
            "dispatch_dense_output_error": (y - dense).abs().max(), "dispatch_dense_gradient_error": gradient_error(g, dense_g),
            "scalar_output_error": oracle.max_error(plain(y), scalar), "all_coordinates_difference_count": len(difference),
            "all_coordinates_difference_max_error": max(difference)})
    normalized = clone_parameters(initial)
    yn, _ = moe.forward(normalized, k=1, normalize=True)
    gn = gradients(moe.primary_loss(yn), normalized)
    p = clone_parameters(initial)
    z = p["x"] @ p["router"]
    probability = torch.softmax(z, dim=-1)
    aux, fraction, mean = moe.auxiliary(probability, config["moe"]["auxiliary_alpha"])
    automatic = torch.autograd.grad(aux, z)[0]
    analytic = moe.auxiliary_logit_gradient(probability, config["moe"]["auxiliary_alpha"])
    alpha = config["moe"]["auxiliary_alpha"]
    grouped = (moe.auxiliary(probability[:3], alpha)[0] + moe.auxiliary(probability[3:], alpha)[0]) / 2
    saved["top1_gate_comparison"] = plain({"raw_router_gradient_max": tensor(saved["cases"]["top1_raw"]["gradients"]["router"]).abs().max(),
        "normalized_router_gradient_max": gn["router"].abs().max(), "normalized_output": yn})
    saved["auxiliary"] = plain({"alpha": config["moe"]["auxiliary_alpha"], "f": fraction, "P": mean,
        "whole_group_loss": aux, "mean_of_two_group_losses": grouped,
        "logit_gradient": automatic, "analytic_logit_gradient": analytic,
        "gradient_error": (automatic - analytic).abs().max()})
    saved["resource_counts"] = {"weights": 112, "float64_weight_bytes": 896, "top1_path_weights": 40,
        "top2_path_weights": 64, "batch_expert_union": 3, "top2_dispatch_rows": 12, "dense_reference_expert_rows": 24}
    return saved


def dependency_report(p, tokens, documents, config, mode):
    embedded = p["embedding"][tokens].detach().requires_grad_(True)
    function = lambda value: mtp.forward(p, tokens, documents, config, mode, embedded=value)
    jac = torch.autograd.functional.jacobian(function, embedded, vectorize=True)
    b, t = tokens.shape
    forbidden_max, forbidden_count, added_max = 0.0, 0, 0.0
    for row in range(b):
        for position in range(t):
            for head in range(config["mtp"]["prediction_heads"]):
                active = bool(mtp.prefix_valid(documents, head if mode == "sequential" else 0)[row, position])
                bound = position + (head if mode == "sequential" else 0)
                allowed = torch.zeros_like(documents, dtype=torch.bool)
                if active:
                    allowed[row] = (documents[row] == documents[row, position]) & (torch.arange(t) <= bound)
                derivative = jac[row, position, head]
                forbidden = derivative.masked_select((~allowed)[None, :, :, None].expand_as(derivative))
                forbidden_count += forbidden.numel()
                if forbidden.numel():
                    forbidden_max = max(forbidden_max, float(forbidden.abs().max()))
                if mode == "sequential" and active and head > 0:
                    added_max = max(added_max, float(derivative[:, row, bound].abs().max()))
    original = function(embedded)
    changed = embedded.detach().clone()
    changed[0, 1] += tensor([0.2, -0.15, 0.1, 0.05])
    modified = function(changed)
    return plain({"jacobian_shape": list(jac.shape), "forbidden_entries_checked": forbidden_count,
                  "forbidden_max_abs": forbidden_max, "allowed_teacher_future_max_abs": added_max,
                  "change_at_input_position_0_1_effect_at_anchor_0_0": (original[0, 0] - modified[0, 0]).abs().amax(-1)})


def mtp_report(config, mode):
    tokens, documents = mtp.inputs(config)
    initial = mtp.make_parameters(config, mode)
    p = clone_parameters(initial)
    logits = mtp.forward(p, tokens, documents, config, mode)
    sums, counts, labels, mask = mtp.loss_components(logits, tokens, documents)
    loss, _ = mtp.combine_loss(sums, counts, config["mtp"]["lambda"])
    head_sum = mtp.per_head_gradient_sum(p, logits, tokens, documents, config)
    total_gradients = gradients(loss, p)
    other = clone_parameters(initial)
    independent = mtp.forward_by_documents(other, tokens, documents, config, mode)
    other_sums, other_counts, _, _ = mtp.loss_components(independent, tokens, documents)
    other_loss, _ = mtp.combine_loss(other_sums, other_counts, config["mtp"]["lambda"])
    other_gradients = gradients(other_loss, other)
    micro_correct = {key: torch.zeros_like(value) for key, value in p.items()}
    micro_wrong = {key: torch.zeros_like(value) for key, value in p.items()}
    micro_counts = []
    for row in range(tokens.shape[0]):
        mini = clone_parameters(initial)
        z = mtp.forward(mini, tokens[row:row + 1], documents[row:row + 1], config, mode)
        ls, ns, _, _ = mtp.loss_components(z, tokens[row:row + 1], documents[row:row + 1])
        correct_loss, _ = mtp.combine_loss(ls, ns, config["mtp"]["lambda"], global_counts=counts)
        incorrect_loss, _ = mtp.combine_loss(ls, ns, config["mtp"]["lambda"])
        cg = gradients(correct_loss, mini, retain_graph=True)
        wg = gradients(incorrect_loss / tokens.shape[0], mini)
        micro_counts.append(ns)
        for key in p:
            micro_correct[key] += cg[key]
            micro_wrong[key] += wg[key]
    zero = clone_parameters(initial)
    zero_logits = mtp.forward(zero, tokens, documents, config, mode)
    zs, zn, _, _ = mtp.loss_components(zero_logits, tokens, documents)
    zero_loss, _ = mtp.combine_loss(zs, zn, 0.0)
    zero_gradients = gradients(zero_loss, zero)
    base = clone_parameters(initial)
    h, _ = mtp.shared(base, tokens, documents, config)
    if mode == "parallel":
        h = mtp.block(base, "head0", h, documents, documents >= 0, config)
    main_logits = h @ base["unembedding"]
    main_loss = F.cross_entropy(main_logits[mask[:, :, 0]], labels[:, :, 0][mask[:, :, 0]], reduction="sum") / counts[0]
    base_gradients = gradients(main_loss, base)
    scalar = oracle.mtp_forward(plain(initial), tokens.tolist(), documents.tolist(), config, mode)
    scalar_sums, scalar_counts = oracle.mtp_components(scalar, tokens.tolist(), documents.tolist(), config["mtp"]["prediction_heads"])
    finite_difference = []
    selected = [("embedding", (3, 0)), ("unembedding", (1, 3)), ("trunk.q", (0, 1)), ("trunk.gain1", (0,))]
    if mode == "parallel":
        selected += [("head0.w2", (1, 2)), ("head1.k", (2, 1)), ("head2.gain2", (2,))]
    else:
        selected += [("depth1.gain_previous", (1,)), ("depth1.projection", (5, 2)), ("depth2.block.q", (2, 1)), ("depth2.gain_token", (3,))]
    for key, indices in selected:
        values = []
        for step in [1e-4, 1e-5, 1e-6]:
            numerical = oracle.finite_difference(plain(initial), key, indices,
                lambda q: oracle.mtp_loss(q, tokens.tolist(), documents.tolist(), config, mode), step)
            values.append({"step": step, "value": numerical, "absolute_error": abs(numerical - float(total_gradients[key][indices]))})
        finite_difference.append({"parameter": key, "indices": list(indices), "analytic": float(total_gradients[key][indices]), "differences": values})
    result = plain({"mode": mode, "parameters": initial, "parameter_count": sum(v.numel() for v in initial.values()),
        "logits": logits, "labels": labels, "mask": mask, "loss_sums": sums, "counts": counts, "loss": loss,
        "raw_sum": sum(sums), "effective_pair_mean": sum(sums) / sum(counts),
        "unweighted_head_mean": sum(s / n for s, n in zip(sums, counts) if n) / len(sums),
        "gradients": total_gradients, "per_head_summed_gradients": head_sum,
        "independent_document_gradients": other_gradients, "microbatch_gradients": micro_correct,
        "microbatch_counts": micro_counts,
        "checks": {"scalar_output_error": oracle.max_error(plain(logits), scalar),
                   "scalar_loss_sum_error": max(abs(float(s.detach()) - v) for s, v in zip(sums, scalar_sums)),
                   "scalar_counts": scalar_counts, "packed_document_output_error": (logits - independent).abs().max(),
                   "packed_document_gradient_error": gradient_error(total_gradients, other_gradients),
                   "per_head_gradient_error": gradient_error(total_gradients, head_sum),
                   "weighted_microbatch_gradient_error": gradient_error(total_gradients, micro_correct),
                   "wrong_microbatch_mean_gradient_error": gradient_error(total_gradients, micro_wrong),
                   "lambda_zero_base_gradient_error": gradient_error(zero_gradients, base_gradients)},
        "finite_difference": finite_difference,
        "dependencies": dependency_report(clone_parameters(initial), tokens, documents, config, mode)})
    if mode == "parallel":
        serial_loss, serial_gradients = mtp.parallel_serial_gradients(clone_parameters(initial), tokens, documents, config)
        _, bad_gradients = mtp.parallel_serial_gradients(clone_parameters(initial), tokens, documents, config, clear_shared=True)
        result["serial"] = plain({"loss": serial_loss, "gradients": serial_gradients,
            "gradient_error": gradient_error(total_gradients, serial_gradients),
            "unembedding_gradient_error": (total_gradients["unembedding"] - serial_gradients["unembedding"]).abs().max(),
            "wrong_clear_unembedding_gradient_error": (total_gradients["unembedding"] - bad_gradients["unembedding"]).abs().max()})
    return result


def build_report(config):
    setup()
    return {"scope": "Original CPU mechanism calculations; no optimizer steps, training, model weights, API or GPU measurements",
            "environment": {"python": platform.python_version(), "torch": torch.__version__, "dtype": "float64", "device": "cpu", "threads": 1},
            "config": config, "sources": source_hashes(), "moe": moe_report(config),
            "mtp": {mode: mtp_report(config, mode) for mode in ("parallel", "sequential")},
            "draft_counterexample": {"joint": [[0.21, 0.39], [0.39, 0.01]], "marginal_A": [0.6, 0.6],
                "independent_argmax": "AA", "autoregressive_greedy": "AB", "conditional_B_given_A": 0.65}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Create a new directory; existing paths are refused")
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        parser.error(f"Refusing to overwrite existing output: {args.output}")
    result = build_report(load_config())
    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output is None:
        print(payload, end="")
    else:
        # Atomic directory creation protects against a concurrent creator after the first check.
        args.output.mkdir(parents=True, exist_ok=False)
        with (args.output / "report.json").open("x", encoding="utf8") as handle:
            handle.write(payload)
        print(json.dumps({"saved": str(args.output / "report.json"), "scope": result["scope"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
