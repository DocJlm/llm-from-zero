"""Behavior checks with explicit counterexamples, including the command-line contract."""
import hashlib
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import torch
import torch.nn.functional as F
from common import HERE, clone_parameters, gradients, load_config, setup, tensor
import moe
import mtp
import scalar_oracle as oracle
from run import build_report, moe_report


def alpha_configuration_checks():
    """Only the repaired MoE report: configured positive and zero alpha, no MTP replay."""
    config = load_config()
    baseline = json.loads((HERE / "runs/cpu-fixed-v1/report.json").read_text(encoding="utf8"))["moe"]
    checks = []
    for alpha in (.03, 0.0):
        changed = copy.deepcopy(config)
        changed["moe"]["auxiliary_alpha"] = alpha
        result = moe_report(changed)
        p = moe.make_parameters(changed)
        probability = torch.softmax(p["x"] @ p["router"], dim=-1)
        wanted = (moe.auxiliary(probability[:3], alpha)[0] + moe.auxiliary(probability[3:], alpha)[0]) / 2
        actual = result["auxiliary"]
        factor = alpha / baseline["auxiliary"]["alpha"]
        checks.append((f"configured_alpha_{alpha:g}_used_in_whole_and_grouped_reports",
            actual["alpha"] == alpha and
            abs(actual["mean_of_two_group_losses"] - float(wanted.detach())) < 1e-12 and
            abs(actual["whole_group_loss"] - baseline["auxiliary"]["whole_group_loss"] * factor) < 1e-12 and
            abs(actual["mean_of_two_group_losses"] - baseline["auxiliary"]["mean_of_two_group_losses"] * factor) < 1e-12 and
            actual["gradient_error"] < 1e-12 and result["cases"] == baseline["cases"]))
    return checks


def main():
    setup()
    config = load_config()
    report = build_report(config)
    checked = []

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checked.append(name)

    def rejected(action):
        try:
            action()
        except ValueError:
            return True
        return False

    cases = report["moe"]["cases"]
    check("explicit_top1_and_top2_assignment", cases["top1_raw"]["route"]["ids"] == [[0],[0],[0],[1],[1],[2]] and
          cases["top2_raw"]["route"]["ids"] == [[0,1],[0,2],[0,1],[1,2],[1,0],[2,1]])
    check("dispatch_and_dense_all_outputs_and_gradients", all(c["dispatch_dense_output_error"] < 1e-12 and c["dispatch_dense_gradient_error"] < 1e-12 for c in cases.values()))
    check("scalar_forward_and_all136_coordinate_moe_differences", all(c["scalar_output_error"] < 1e-12 and c["all_coordinates_difference_count"] == 136 and c["all_coordinates_difference_max_error"] < 2e-8 for c in cases.values()))
    check("empty_expert_zero_ffn_gradient", all(tensor(c["gradients"]["w1"])[3].abs().max() == 0 and tensor(c["gradients"]["w2"])[3].abs().max() == 0 for c in cases.values()))
    gate = report["moe"]["top1_gate_comparison"]
    check("top1_raw_gate_has_router_gradient_but_renormalized_gate_does_not", gate["raw_router_gradient_max"] > 1e-4 and gate["normalized_router_gradient_max"] < 1e-12)
    p = moe.make_parameters(config)
    with torch.no_grad():
        p["router"].zero_()
    _, ties = moe.forward(p, k=2)
    check("ties_choose_lowest_expert_ids_stably", ties["ids"].tolist() == [[0,1]] * 6)
    capacity = cases["top1_capacity2"]
    check("capacity_exclusive_slots_drop_only_third_token", capacity["route"]["load_after_capacity"] == [2,2,1,0] and capacity["route"]["dropped_rows"] == [2] and capacity["output"][2] == config["moe"]["x"][2])
    p = moe.make_parameters(config)
    y0, _ = moe.forward(p, capacity=0)
    y6, _ = moe.forward(p, capacity=6)
    check("capacity_zero_is_residual_and_large_capacity_is_no_drop", torch.equal(y0, p["x"]) and torch.allclose(y6, tensor(cases["top1_raw"]["output"]), atol=1e-12, rtol=0))
    valid = torch.tensor([True,True,True,True,True,False])
    padded, route = moe.forward(p, valid=valid)
    pg = gradients(moe.primary_loss(padded, valid), p)
    check("padding_excluded_from_router_load_and_loss_denominator", int(route["load_before_capacity"].sum()) == 5 and pg["x"][-1].abs().max() == 0)
    p = moe.make_parameters(config)
    bad = clone_parameters(p)
    with torch.no_grad():
        bad["x"][0,0] = float("nan")
    check("moe_invalid_k_capacity_and_nonfinite_rejected", rejected(lambda: moe.forward(p, k=True)) and rejected(lambda: moe.forward(p, k=2, capacity=2)) and rejected(lambda: moe.forward(bad)))
    aux = report["moe"]["auxiliary"]
    check("auxiliary_analytic_gradient_and_group_scope_difference", aux["gradient_error"] < 1e-12 and abs(aux["whole_group_loss"] - aux["mean_of_two_group_losses"]) > 1e-4)
    for name, passed in alpha_configuration_checks():
        check(name, passed)
    probability = tensor([[.260,.222,.259,.259],[.222,.260,.259,.259]])
    val, f, _ = moe.auxiliary(probability, alpha=1)
    check("unbalanced_auxiliary_below_uniform_reference", abs(float(val) - .964) < 1e-12 and f.tolist() == [.5,.5,0,0])
    check("inclusive_cumsum_counterexample", sum(x < 2 for x in [1,2,3,1,2,1]) == 3 and sum(x < 2 for x in [0,1,2,0,1,0]) == 5)

    tokens, documents = mtp.inputs(config)
    labels, mask = mtp.label_table(tokens, documents, 3)
    ol, on = oracle.label_table(tokens.tolist(), documents.tolist(), 3)
    check("mtp_oracle_all_labels_and_effective_counts", labels.tolist() == ol and on == [7,4,1] and labels[0,0].tolist() == [3,4,2])
    check("eos_target_allowed_but_cross_document_bos_and_padding_ignored", labels[0,2,0] == 2 and labels[0,3,0] == -100 and not mask[tokens == 0].any())
    naive = torch.roll(tokens, shifts=-1, dims=1)
    check("roll_counterexample_creates_cross_document_target", naive[0,3] == 1 and labels[0,3,0] == -100)
    check("exact_parameter_counts_and_scalar_forward", all(c["parameter_count"] == (544 if mode == "parallel" else 504) and c["checks"]["scalar_output_error"] < 1e-12 and c["checks"]["scalar_loss_sum_error"] < 1e-12 for mode,c in report["mtp"].items()))
    check("packed_equals_separate_documents_all_parameters", all(c["checks"]["packed_document_output_error"] < 1e-12 and c["checks"]["packed_document_gradient_error"] < 1e-12 for c in report["mtp"].values()))
    check("per_head_gradient_sum_and_lambda_zero_base", all(c["checks"]["per_head_gradient_error"] < 1e-12 and c["checks"]["lambda_zero_base_gradient_error"] == 0 for c in report["mtp"].values()))
    serial = report["mtp"]["parallel"]["serial"]
    check("serial_boundary_and_shared_unembedding_accumulation", serial["gradient_error"] < 1e-12 and serial["unembedding_gradient_error"] < 1e-12 and serial["wrong_clear_unembedding_gradient_error"] > .01)
    check("unequal_microbatch_global_head_counts_and_wrong_mean_counterexample", all(c["microbatch_counts"] == [[5,3,1],[2,1,0]] and c["checks"]["weighted_microbatch_gradient_error"] < 1e-12 and c["checks"]["wrong_microbatch_mean_gradient_error"] > .01 for c in report["mtp"].values()))
    check("all_logit_channels_jacobian_forbidden_paths_zero", all(c["dependencies"]["forbidden_max_abs"] == 0 and c["dependencies"]["forbidden_entries_checked"] > 22000 for c in report["mtp"].values()))
    a = report["mtp"]["parallel"]["dependencies"]["change_at_input_position_0_1_effect_at_anchor_0_0"]
    b = report["mtp"]["sequential"]["dependencies"]["change_at_input_position_0_1_effect_at_anchor_0_0"]
    check("teacher_future_allowed_only_in_sequential_auxiliary", a == [0,0,0] and b[0] == 0 and b[1] > 1e-4 and b[2] > 1e-4)
    logits = tensor(report["mtp"]["parallel"]["logits"], True)
    sums, counts, _, _ = mtp.loss_components(logits, tokens, documents)
    loss, _ = mtp.combine_loss(sums, counts, config["mtp"]["lambda"])
    g = torch.autograd.grad(loss, logits)[0]
    expected = torch.zeros_like(logits)
    for head in range(3):
        active = mask[:,:,head]
        coefficients = [1/7, .025, .1]
        expected[:,:,head][active] = (torch.softmax(logits[:,:,head][active].detach(), -1) - F.one_hot(labels[:,:,head][active], 8)) * coefficients[head]
    check("ignored_logits_zero_gradient_and_each_head_denominator", torch.equal(g[~mask], torch.zeros_like(g[~mask])) and torch.allclose(g, expected, atol=1e-12, rtol=0))
    short_t, short_d = torch.tensor([[1,2]], dtype=torch.long), torch.tensor([[0,0]], dtype=torch.long)
    short_z = torch.zeros((1,2,3,8), dtype=torch.float64, requires_grad=True)
    ss, sn, _, _ = mtp.loss_components(short_z, short_t, short_d)
    sl, _ = mtp.combine_loss(ss, sn, .2)
    short_g = torch.autograd.grad(sl, short_z)[0]
    check("empty_auxiliary_heads_keep_fixed_divisor_without_nan", sn == [1,0,0] and abs(float(sl.detach()) - 3 * __import__('math').log(2)) < 1e-12 and short_g[:,:,1:].abs().max() == 0)
    check("all_main_targets_empty_is_rejected", rejected(lambda: mtp.combine_loss([tensor(0.),tensor(0.),tensor(0.)], [0,0,0])))
    bad_docs = documents.clone(); bad_docs[0,4:7] = 0
    bad_docs[0,3] = 9
    check("int64_contiguous_documents_and_padding_contract", rejected(lambda: mtp.validate_inputs(tokens.float(), documents, 8)) and rejected(lambda: mtp.validate_inputs(tokens, bad_docs, 8)) and rejected(lambda: mtp.validate_inputs(tokens[:0], documents[:0], 8)))
    check("each_depth_key_and_query_validity", mtp.prefix_valid(documents,1)[0].tolist() == [True,True,True,False,True,True,False,False] and mtp.prefix_valid(documents,2)[0].tolist() == [True,True,False,False,True,False,False,False])
    check("mtp_selected_finite_difference_step_sweep", all(min(v["absolute_error"] for v in item["differences"]) < 3e-8 for c in report["mtp"].values() for item in c["finite_difference"]))
    check("independent_future_argmax_not_autoregressive_greedy", report["draft_counterexample"]["independent_argmax"] == "AA" and report["draft_counterexample"]["autoregressive_greedy"] == "AB")
    with tempfile.TemporaryDirectory(prefix="lab49-cli-") as temporary:
        work = Path(temporary)
        base = [sys.executable, "-X", "utf8", str(HERE / "run.py")]
        printed = subprocess.run(base, cwd=work, capture_output=True, text=True, encoding="utf8", check=True)
        check("foreign_cwd_and_default_no_writes", json.loads(printed.stdout) == report and not list(work.iterdir()))
        output = work / "saved"
        subprocess.run(base + ["--output", str(output)], cwd=work, capture_output=True, text=True, encoding="utf8", check=True)
        path = output / "report.json"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        failed = subprocess.run(base + ["--output", str(output)], cwd=work, capture_output=True, text=True, encoding="utf8")
        check("new_directory_save_and_refuse_overwrite", json.loads(path.read_text(encoding="utf8")) == report and failed.returncode != 0 and "Refusing to overwrite" in failed.stderr and hashlib.sha256(path.read_bytes()).hexdigest() == digest)
    print(json.dumps({"status": "passed", "checks": len(checked), "names": checked}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
