"""Tiny exact distributions with explicitly different autograd graphs."""
import math
import torch

DTYPE = torch.float64
AUTOGRAD_CALLS = 0


def tensor(x, grad=False):
    return torch.tensor(x, dtype=DTYPE, requires_grad=grad)


def plain(x):
    return x.detach().tolist()


def kl(q, p):
    return (q * (q.log() - p.log())).sum()


def ks(q, p):
    lr = p.log() - q.log()
    return -lr, lr.square() / 2, torch.expm1(lr) - lr


def masked_mean(values, mask):
    count = mask.sum()
    if count.item() <= 0:
        raise ValueError("no valid actions for token mean")
    return (values * mask).sum() / count


def measure(f):
    global AUTOGRAD_CALLS
    AUTOGRAD_CALLS = 0
    calls = 0

    def grad_run(z_values, fn):
        nonlocal calls
        global AUTOGRAD_CALLS
        z = tensor(z_values, True)
        value = fn(z)
        calls += 1
        AUTOGRAD_CALLS = calls
        gradient = torch.autograd.grad(value, z)[0]
        return {"autograd_objective_value": value.item(), "gradient": plain(gradient)}

    s = f["single_prefix"]
    c, o, r = tensor(s["current"]), tensor(s["old"]), tensor(s["reference"])
    z = [math.log(v) for v in s["current"]]
    estimate = ks(c, r)
    perm = tensor(s["entropy_permutation"])
    gradients = {
        "entropy": grad_run(z, lambda z: -(z.softmax(0) * z.log_softmax(0)).sum()),
        "old_k1": grad_run(z, lambda z: (o * ks(o, z.softmax(0))[0]).sum()),
        "old_k3": grad_run(z, lambda z: (o * ks(o, z.softmax(0))[2]).sum()),
        "current_full": grad_run(z, lambda z: kl(z.softmax(0), r)),
        "current_direct_k1": grad_run(z, lambda z: (z.softmax(0).detach() * ks(z.softmax(0), r)[0]).sum()),
        "current_direct_k3": grad_run(z, lambda z: (z.softmax(0).detach() * ks(z.softmax(0), r)[2]).sum()),
    }

    def corrected(z, index):
        q = z.softmax(0)
        k = ks(q, r)[index]
        # A derivative-producing scalar, not a KL-valued diagnostic.
        return (q.detach() * (k + k.detach() * z.log_softmax(0))).sum()

    gradients["current_corrected_k1"] = grad_run(z, lambda z: corrected(z, 0))
    gradients["current_corrected_k3"] = grad_run(z, lambda z: corrected(z, 2))
    objectives = {}
    a = s["reward_and_beta_scale"]
    for name, ar, ab in [("base", 1, 1), ("scale_both", a, a), ("scale_reward_only", a, 1)]:
        objectives[name] = grad_run(z, lambda z: ar * (z.softmax(0) * tensor(s["reward"])).sum()
                                   - ab * s["beta"] * kl(z.softmax(0), r))
    single = {"probabilities": {"old": plain(o), "current": plain(c), "reference": plain(r)},
              "values": {"current_reference_kl": kl(c, r).item(), "reference_current_kl": kl(r, c).item(),
                         "old_current_kl": kl(o, c).item(), "equal_snapshot_old_kl": kl(o, o).item(),
                         "equal_snapshot_reference_kl": kl(o, r).item(),
                         "entropy": (-(c * c.log()).sum()).item(),
                         "permuted_entropy": (-(perm * perm.log()).sum()).item(),
                         "permuted_reference_kl": kl(perm, r).item(),
                         "uniform_reference_kl": kl(c, torch.full_like(c, 1/3)).item()},
              "estimates": {"k1": plain(estimate[0]), "k2": plain(estimate[1]), "k3": plain(estimate[2]),
                            **{"mean_k" + str(i+1): (c * k).sum().item() for i, k in enumerate(estimate)}},
              "gradients": gradients, "reward_objectives": objectives}

    support = []
    for entry in f["support_cases"]:
        q, p = tensor(entry["q"]), tensor(entry["p"])
        active = q > 0
        if torch.any((p == 0) & active):
            support.append({"status": "infinite", "reason": "comparison_zero_where_sample_positive"})
        else:
            q, p = q[active], p[active]
            support.append({"status": "finite", "kl": kl(q, p).item(),
                            "expected_ratio": (q * (p/q)).sum().item(),
                            "k3_mean": (q * ks(q, p)[2]).sum().item()})

    t = f["tree"]
    tp, tr, to = tensor(t["current_probability_A"]), tensor(t["reference_probability_A"]), tensor(t["old_probability_A"])
    tz = [math.log(v / (1-v)) for v in t["current_probability_A"]]

    def path_probabilities(p):
        return torch.stack([p[0]*p[1], p[0]*(1-p[1]), (1-p[0])*p[2], (1-p[0])*(1-p[2])])

    def local_kls(p):
        return p * (p.log()-tr.log()) + (1-p) * ((1-p).log()-(1-tr).log())

    def frozen(z):
        p = z.sigmoid()
        k = local_kls(p)
        return k[0] + p[0].detach()*k[1] + (1-p[0].detach())*k[2]

    path_probs, ref_probs, local = path_probabilities(tp), path_probabilities(tr), local_kls(tp)
    tree_full = grad_run(tz, lambda z: kl(path_probabilities(z.sigmoid()), ref_probs))
    tree_frozen = grad_run(tz, frozen)
    ratios, future_terms = [], []
    for first, second in [(1,1), (1,0), (0,1), (0,0)]:
        branch = 1 if first else 2
        pc = torch.stack([tp[0] if first else 1-tp[0], tp[branch] if second else 1-tp[branch]])
        pr = torch.stack([tr[0] if first else 1-tr[0], tr[branch] if second else 1-tr[branch]])
        ell = pc.log() - pr.log()
        ratios.append(plain(ell))
        score = torch.zeros(3, dtype=DTYPE)
        score[0] = (first-tp[0])*ell.sum()
        score[branch] = (second-tp[branch])*ell[1]
        future_terms.append(score)
    # With fixed reference, the direct derivative sum of log current has mean 0.
    # Causality removes earlier log-ratios: score_t uses only ell_u for u >= t.
    future = (path_probs[:, None] * torch.stack(future_terms)).sum(0)
    chain = local[0]+tp[0]*local[1]+(1-tp[0])*local[2]
    tree = {"paths": t["paths"], "current_path_probabilities": plain(path_probs),
            "reference_path_probabilities": plain(ref_probs), "path_token_log_ratios": ratios,
            "local_kls": plain(local), "sequence_kl": kl(path_probs, ref_probs).item(),
            "prefix_chain_kl": chain.item(),
            "old_prefix_value": (local[0]+to[0]*local[1]+(1-to[0])*local[2]).item(),
            "equal_length_token_mean": (chain/2).item(), "full": tree_full,
            "frozen_prefix": tree_frozen,
            "root_prefix_derivative": (tp[0]*(1-tp[0])*(local[1]-local[2])).item(),
            "future_score_gradient": plain(future)}

    def layout(sentinel):
        nonlocal calls
        global AUTOGRAD_CALLS
        d = f["variable_length_layout"]
        v = tensor([math.log(d["current_continue_probability"]/(1-d["current_continue_probability"])),
                    math.log(d["current_second_A_probability"]/(1-d["current_second_A_probability"]))], True)
        log_yes = torch.nn.functional.logsigmoid(v)
        log_no = torch.nn.functional.logsigmoid(-v)
        r0, r1 = d["reference_continue_probability"], d["reference_second_A_probability"]
        first, stop = log_yes[0]-math.log(r0), log_no[0]-math.log(1-r0)
        second_a, second_stop = log_yes[1]-math.log(r1), log_no[1]-math.log(1-r1)
        matrix = torch.stack([torch.stack([first, second_a]), torch.stack([first, second_stop]),
                              torch.stack([stop, tensor(sentinel)])])
        mask = tensor(d["valid_mask"])
        objective = masked_mean(matrix, mask)
        calls += 1
        AUTOGRAD_CALLS = calls
        parameter_gradient, cells = torch.autograd.grad(objective, (v, matrix))
        masked = matrix*mask
        cp = v.sigmoid().detach()
        seq_p = torch.stack([cp[0]*cp[1], cp[0]*(1-cp[1]), 1-cp[0]])
        seq_r = tensor([r0*r1, r0*(1-r1), 1-r0])
        return {"raw_token_log_ratios": plain(matrix), "masked_token_log_ratios": plain(masked),
                "valid_token_count": int(mask.sum().item()), "episode_count": 3,
                "episode_sum_mean": masked.sum(1).mean().item(), "whole_token_mean": objective.item(),
                "per_episode_length_mean": (masked.sum(1)/mask.sum(1)).mean().item(),
                "parameter_gradient": plain(parameter_gradient), "log_ratio_cell_gradient": plain(cells),
                "true_sequence_kl": kl(seq_p, seq_r).item()}

    before = layout(f["variable_length_layout"]["pad_sentinel_before"])
    after = layout(f["variable_length_layout"]["pad_sentinel_after"])
    empty_rejected = False
    try:
        masked_mean(tensor([1., 2.]), tensor([0., 0.]))
    except ValueError:
        empty_rejected = True
    return {"single": single, "support": support, "tree": tree,
            "layout_before": before, "layout_after": after,
            "empty_mask_rejected": empty_rejected, "autograd_call_count": calls}
