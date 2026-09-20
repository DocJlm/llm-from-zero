"""Independent CPU autograd review; no model training or upstream helper imports."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import tempfile
import torch

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / "research/reading"
DTYPE = torch.float64
CHECKS = []


def tensor(value):
    return torch.tensor(value, dtype=DTYPE)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def equal(name, actual, expected, tolerance=2e-12):
    actual, expected = torch.as_tensor(actual), torch.as_tensor(expected)
    error = (actual - expected).detach().abs().max().item()
    assert math.isfinite(error) and error <= tolerance, (name, error, tolerance)
    CHECKS.append({"name": name, "passed": True, "max_absolute_error": error, "tolerance": tolerance})
    return error


def condition(name, passed, detail=None):
    assert passed, (name, detail)
    CHECKS.append({"name": name, "passed": True, "detail": detail})


def gradient(function, point, graph=False):
    point = point.detach().clone().requires_grad_(True)
    value = function(point)
    return value, torch.autograd.grad(value, point, create_graph=graph)[0]


def difference(function, point, step=1e-5):
    columns = []
    for index in range(point.numel()):
        offset = torch.zeros_like(point)
        offset[index] = step
        columns.append((function(point + offset) - function(point - offset)) / (2 * step))
    return torch.stack(columns, dim=-1)


def ce_value(z, teacher, temperature):
    logq = (z / temperature).log_softmax(-1)
    p = (teacher / temperature).softmax(-1)
    return -(p * logq).sum() * temperature**2


def temperature_checks():
    outputs = []
    cases = [(tensor([.3, -.2, .1]), tensor([2., 0., -1.]), [1., 2., 10., 100.]),
             (tensor([-.4, .8, 1.1, -1.3]), tensor([1.2, -.7, .1, 2.3]), [.6, 2.5])]
    for group, (z, v, temperatures) in enumerate(cases):
        for temp in temperatures:
            f = lambda point: ce_value(point, v, temp)
            value, grad = gradient(f, z)
            p, q = (v / temp).softmax(-1), (z / temp).softmax(-1)
            exact = temp * (q - p)
            equal(f"temperature_{group}_{temp}_gradient", grad, exact, 2e-10)
            def kl_function(point):
                logp = (v / temp).log_softmax(-1)
                return (logp.exp() * (logp - (point / temp).log_softmax(-1))).sum() * temp**2
            kl, klgrad = gradient(kl_function, z)
            entropy = -(p * (v / temp).log_softmax(-1)).sum()
            equal(f"temperature_{group}_{temp}_ce_kl_gradient", grad, klgrad, 2e-10)
            equal(f"temperature_{group}_{temp}_ce_kl_value_gap", value-kl, temp**2*entropy, 2e-10)
            finite = None
            if temp <= 2.5:
                finite = difference(f, z)
                equal(f"temperature_{group}_{temp}_finite_difference", grad, finite, 2e-8)
            center_limit = ((z-z.mean())-(v-v.mean())) / z.numel()
            outputs.append({"group": group, "temperature": temp, "student_logits": z.tolist(), "teacher_logits": v.tolist(),
                            "scaled_ce": value.item(), "scaled_kl": kl.item(), "gradient": grad.tolist(),
                            "exact": exact.tolist(), "finite_difference": None if finite is None else finite.tolist(),
                            "centered_high_temperature_limit": center_limit.tolist()})
    old = json.loads((READING / "distillation-primary-arithmetic.json").read_text(encoding="utf-8"))
    for now, previous in zip(outputs[:4], old["temperature"], strict=True):
        equal(f"temperature_{now['temperature']}_prior_standard_library", tensor(now["gradient"]), tensor(previous["scaled_gradient"]), 2e-10)
    return outputs


def jsd_probability(q, p, beta, stopped=False, fixed_m=None):
    mixture = beta * p + (1-beta) * q if fixed_m is None else fixed_m
    if stopped:
        mixture = mixture.detach()
    return beta * (p * (p.log() - mixture.log())).sum() + (1-beta) * (q * (q.log() - mixture.log())).sum()


def jsd_checks():
    outputs = []
    cases = [(tensor([.7, .2, .1]), tensor([.2, .3, .5]).log(), .5, 1.),
             (tensor([.4, .1, .2, .3]), tensor([-.4, .8, 1.1, -1.3]), .3, 1.7)]
    for index, (p, z, beta, temp) in enumerate(cases):
        q = (z / temp).softmax(-1)
        m = beta * p + (1-beta) * q
        full = lambda point: jsd_probability((point/temp).softmax(-1), p, beta)
        stopped = lambda point: jsd_probability((point/temp).softmax(-1), p, beta, stopped=True)
        frozen = lambda point: jsd_probability((point/temp).softmax(-1), p, beta, fixed_m=m)
        value, gfull = gradient(full, z)
        _, gstop = gradient(stopped, z)
        _, gfixed = gradient(frozen, z)
        equal(f"jsd_{index}_first_logit_gradient", gfull, gstop)
        equal(f"jsd_{index}_fixed_basepoint_first_gradient", gfull, gfixed)
        _, prob_full = gradient(lambda probability: jsd_probability(probability, p, beta), q)
        _, prob_stop = gradient(lambda probability: jsd_probability(probability, p, beta, stopped=True), q)
        equal(f"jsd_{index}_probability_gradient_constant", prob_stop-prob_full, torch.full_like(q, 1-beta))
        hfull = torch.autograd.functional.hessian(full, z)
        hstop = torch.autograd.functional.hessian(stopped, z)
        hfixed = torch.autograd.functional.hessian(frozen, z)
        jac = torch.autograd.functional.jacobian(lambda point: (point/temp).softmax(-1), z)
        expected = -(1-beta)**2 * jac.T @ torch.diag(m.reciprocal()) @ jac
        equal(f"jsd_{index}_Hessian_difference_formula", hfull-hstop, expected)
        equal(f"jsd_{index}_stopped_Hessian_equals_frozen_basepoint", hstop, hfixed)
        condition(f"jsd_{index}_Hessians_distinct", (hfull-hstop).abs().max().item() > .005)
        # These are two different finite-difference questions. Re-evaluating detach
        # recomputes m at each perturbed point; a frozen local surrogate does not.
        fd_dynamic = difference(lambda point: gradient(stopped, point)[1], z)
        fd_frozen = difference(lambda point: gradient(frozen, point)[1], z)
        equal(f"jsd_{index}_recomputed_detach_gradient_field_FD", fd_dynamic, hfull, 2e-8)
        equal(f"jsd_{index}_frozen_m_gradient_field_FD", fd_frozen, hstop, 2e-8)
        row = {"teacher": p.tolist(), "student": q.tolist(), "beta": beta, "temperature": temp,
               "value": value.item(), "probability_gradient": {"full": prob_full.tolist(), "detached_m": prob_stop.tolist()},
               "logit_gradient": {"full": gfull.tolist(), "detached_m": gstop.tolist()},
               "Hessian": {"full": hfull.tolist(), "detached_m_AD": hstop.tolist(), "difference": (hfull-hstop).tolist(),
                           "formula": expected.tolist(), "recomputed_detach_gradient_FD": fd_dynamic.tolist(),
                           "frozen_m_gradient_FD": fd_frozen.tolist()}}
        if index == 0:
            old = json.loads((READING / "distillation-primary-jsd-detach.json").read_text(encoding="utf-8"))
            equal("jsd_prior_first_gradient", gfull, tensor(old["logit_gradient"]["full"]))
            equal("jsd_prior_full_Hessian_FD", hfull, tensor(old["hessian"]["full"]), 2e-8)
            equal("jsd_prior_stopped_Hessian_FD", hstop, tensor(old["hessian"]["stopped_m"]), 2e-8)
        outputs.append(row)
    # Separately verify the prior three-event forward/reverse KL and three JSD values.
    old = json.loads((READING / "distillation-primary-arithmetic.json").read_text(encoding="utf-8"))
    p, z = cases[0][:2]
    for previous in old["divergences"]:
        beta = previous["beta"]
        def function(point):
            logq = point.log_softmax(-1)
            if beta == 0:
                return (p * (p.log()-logq)).sum()
            if beta == 1:
                return (logq.exp()*(logq-p.log())).sum()
            return jsd_probability(logq.exp(), p, beta)
        value, grad = gradient(function, z)
        equal(f"divergence_{beta}_prior_value", value, tensor(previous["loss"]))
        equal(f"divergence_{beta}_prior_gradient", grad, tensor(previous["gradient"]))
    return outputs


def two_step_values(theta, teacher_A, frozen_measure=False, objective="KL"):
    # Three independent Bernoulli logits: root, after A, after B.
    a = theta.sigmoid()
    q = torch.stack([a, 1-a], dim=-1)
    p = torch.stack([teacher_A, 1-teacher_A], dim=-1)
    logq = torch.stack([torch.nn.functional.logsigmoid(theta), torch.nn.functional.logsigmoid(-theta)], dim=-1)
    ce = -(p * logq).sum(-1)
    entropy = -(p * p.log()).sum(-1)
    local = ce-entropy if objective == "KL" else (ce if objective == "CE" else entropy)
    masses, costs = [], []
    for first in range(2):
        for last in range(2):
            masses.append(q[0, first] * q[first+1, last])
            costs.append((local[0] + local[first+1])/2)
    masses, costs = torch.stack(masses), torch.stack(costs)
    weights = masses.detach() if frozen_measure else masses
    return (weights*costs).sum(), masses, costs


def on_policy_checks():
    outputs = []
    cases = [(tensor([.25, .8, .8]), tensor([.6, .9, .1])),
             (tensor([.35, .65, .45]), tensor([.55, .8, .3]))]
    for index, (probability_A, teacher) in enumerate(cases):
        theta = probability_A.log() - (1-probability_A).log()
        item = {"student_A": probability_A.tolist(), "teacher_A": teacher.tolist(), "theta": theta.tolist(), "objectives": {}}
        for objective in ["KL", "CE"]:
            fullfun = lambda point: two_step_values(point, teacher, False, objective)[0]
            semifun = lambda point: two_step_values(point, teacher, True, objective)[0]
            value, fullgrad = gradient(fullfun, theta)
            _, semigrad = gradient(semifun, theta)
            _, masses, costs = two_step_values(theta, teacher, False, objective)
            mass_jac = torch.autograd.functional.jacobian(lambda point: two_step_values(point, teacher, False, objective)[1], theta)
            score_grads = mass_jac / masses[:, None]
            score_sum = (masses[:, None] * costs[:, None] * score_grads).sum(0)
            equal(f"prefix_{index}_{objective}_score_decomposition", fullgrad, semigrad+score_sum)
            equal(f"prefix_{index}_{objective}_full_FD", fullgrad, difference(fullfun, theta), 2e-8)
            # To check a semigradient by scalar finite differences, freeze masses
            # at the base point, not merely call detach again at perturbed points.
            frozen_scalar = lambda point: (masses * two_step_values(point, teacher, False, objective)[2]).sum()
            equal(f"prefix_{index}_{objective}_semi_FD", semigrad, difference(frozen_scalar, theta), 2e-8)
            equal(f"prefix_{index}_{objective}_mass_normalized", masses.sum(), tensor(1.))
            item["objectives"][objective] = {"value": value.item(), "masses": masses.tolist(), "per_trajectory_mean": costs.tolist(),
                                                   "full_gradient": fullgrad.tolist(), "semigradient": semigrad.tolist(), "score_term": score_sum.tolist()}
        entropy_fun = lambda point: two_step_values(point, teacher, False, "entropy")[0]
        entropy, entropy_grad = gradient(entropy_fun, theta)
        kl, ce = item["objectives"]["KL"], item["objectives"]["CE"]
        equal(f"prefix_{index}_CE_KL_semigradients_equal", tensor(ce["semigradient"]), tensor(kl["semigradient"]))
        equal(f"prefix_{index}_CE_KL_value_entropy", tensor(ce["value"]-kl["value"]), entropy)
        equal(f"prefix_{index}_CE_KL_full_entropy_gradient", tensor(ce["full_gradient"])-tensor(kl["full_gradient"]), entropy_grad)
        H = -(teacher*teacher.log()+(1-teacher)*(1-teacher).log())
        analytic_entropy = torch.zeros(3, dtype=DTYPE)
        analytic_entropy[0] = probability_A[0]*(1-probability_A[0])*(H[1]-H[2])/2
        equal(f"prefix_{index}_entropy_gradient_analytic", entropy_grad, analytic_entropy)
        item["expected_teacher_entropy"] = entropy.item()
        item["teacher_entropy_each_prefix"] = H.tolist()
        item["expected_teacher_entropy_gradient"] = entropy_grad.tolist()
        if index == 0:
            old = json.loads((READING / "distillation-primary-arithmetic.json").read_text(encoding="utf-8"))["on_policy"]
            for field, current in [("semigradient", kl["semigradient"][0]), ("score_function", kl["score_term"][0]), ("full_gradient", kl["full_gradient"][0])]:
                equal(f"prefix_original_root_{field}", tensor(current), tensor(old[field]))
            condition("prefix_original_equal_teacher_entropies_hide_full_CE_difference", entropy_grad.abs().max().item() < 1e-14)
            item["comparison_scope"] = "Original fixture trains only theta[0]; extra two components here are independently diagnostic, not claimed in the prior report."
        else:
            condition("prefix_new_unequal_teacher_entropy_changes_full_gradient", entropy_grad.abs().max().item() > .005)
        outputs.append(item)
    return outputs


def reduction_checks():
    teacher = tensor([[[1,0,-1,2],[.2,.3,-.1,.5],[2,-1,.5,.1]], [[-.3,1,.2,.4],[1,2,-1,.3],[.1,-.2,.4,-.5]]])
    student = tensor([[[.2,.3,.4,-1],[1,0,.5,-.1],[.7,-.4,.2,.1]], [[1,-1,0,.3],[.5,-.2,.1,.7],[.8,.1,-.3,.2]]])
    labels = torch.tensor([[4,-100,-100],[1,2,3]])
    mask = labels != -100
    def losses(point):
        lp, lq = teacher.log_softmax(-1), point.log_softmax(-1)
        return (lp.exp()*(lp-lq)).sum(-1)
    def token_average(point, valid):
        if not bool(valid.any()):
            raise ValueError("No effective targets in this teaching reduction")
        return losses(point)[valid].sum()/valid.sum()
    value, grad = gradient(lambda z: token_average(z, mask), student)
    expected = (student.softmax(-1)-teacher.softmax(-1))*mask[...,None]/4
    equal("reduction_effective_target_gradient", grad, expected)
    equal("reduction_ignored_positions_zero", grad[~mask], torch.zeros_like(grad[~mask]))
    per_sequence = ((losses(student)*mask).sum(-1)/mask.sum(-1)).mean()
    condition("reduction_two_weightings_differ", abs(value.item()-per_sequence.item())>.001)
    try:
        token_average(student, torch.zeros_like(mask))
    except ValueError:
        condition("reduction_explicit_empty_rejection", True)
    else:
        raise AssertionError("Empty target batch did not fail")
    # This mirrors only the source's final 0/0 reduction numerically, not its trainer.
    condition("historical_source_empty_0_over_0_is_nan", torch.isnan(tensor(0.)/tensor(0.)).item())
    return {"shape": list(student.shape), "student_logits": student.tolist(), "teacher_logits": teacher.tolist(),
            "labels_only_used_as_mask": labels.tolist(), "effective_targets": 4, "per_row": [1,3],
            "token_mean": value.item(), "sequence_mean": per_sequence.item(), "per_token_divergence": losses(student).tolist(),
            "scope": "labels value 4 is deliberately out of four-class range: this mathematical KL uses only its mask, not a hard target class. No upstream trainer executed."}


def verify_author_identity():
    path = READING / "distillation-primary-freeze.json"
    frozen = json.loads(path.read_text(encoding="utf-8"))
    records = frozen["products"] + frozen["sources_acquired_not_all_fully_read"]
    for record in records:
        target = ROOT / record["path"]
        assert target.stat().st_size == record["bytes"] and digest(target) == record["sha256"], record["path"]
    return {"freeze_path": path.relative_to(ROOT).as_posix(), "freeze_sha256": digest(path),
            "verified_products": len(frozen["products"]), "verified_acquired_objects": len(frozen["sources_acquired_not_all_fully_read"]),
            "scope": "Identity checks only; acquired objects are not thereby read."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output and args.output.exists():
        raise FileExistsError(f"Refuse to replace existing review: {args.output}")
    torch.set_num_threads(1)
    identity = verify_author_identity()
    report = {"schema": "distillation-independent-review-v1", "date": "2026-09-20", "reviewer": "/root/read_foundations",
              "environment": {"python": platform.python_version(), "torch": str(torch.__version__), "device": "cpu", "dtype": "float64"},
              "plan_sha256": digest(READING / "distillation-independent-review-plan.md"), "script_sha256": digest(Path(__file__)),
              "author_identity": identity, "temperature": temperature_checks(), "jsd": jsd_checks(),
              "on_policy": on_policy_checks(), "reduction": reduction_checks(),
              "checks": CHECKS, "check_count": len(CHECKS), "passed": True,
              "scope": "Independent torch expressions/autograd/Hessians/finite differences and exact finite enumeration. No author helper imports, upstream execution, model training, weights, sampling, APIs or GPU."}
    encoded = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n"
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(encoded)
    print(json.dumps({"passed": True, "checks": len(CHECKS), "author_identity": identity,
                      "max_recorded_error": max(c.get("max_absolute_error", 0.) for c in CHECKS),
                      "unequal_entropy_case": report["on_policy"][1]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
