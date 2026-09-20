"""Standard-library oracle: explicit scores, scalar algebra and complete paths.

Never imports the Torch implementation. No samples, optimizer or upstream code.
"""
from __future__ import annotations
import hashlib
import importlib.metadata
import json
import math
import platform
from pathlib import Path

LAB = Path(__file__).resolve().parent
FIXTURE_SHA = "f1685eef78aed4cffd38a7e8525056d1e1a80f250c4fdfc388a9fd5c52e28ae7"
SOURCE_FILES = ["mechanisms.py", "oracle.py", "checks.py", "run_lab.py", "verify_saved.py", "fixture.json", "requirements.txt", "sources.json"]
CORE_IDS = [f"{i:02d}" for i in range(1, 29)]


def load_fixture():
    b = (LAB / "fixture.json").read_bytes()
    if hashlib.sha256(b).hexdigest() != FIXTURE_SHA:
        raise ValueError("fixed fixture identity changed")
    return json.loads(b)


def identity_bundle():
    files = []
    for name in SOURCE_FILES:
        data = (LAB / name).read_bytes()
        files.append({"path": "labs/60-policy-divergence/" + name,
                      "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return {"schema": "lab60-identity-v1", "files": files,
            "software": {"python": platform.python_version(),
                         "torch_distribution": importlib.metadata.version("torch"),
                         "device": "cpu", "dtype": "float64", "threads": 1},
            "roles": {"old": "fixed behavior snapshot", "current": "variable logits",
                      "reference": "fixed independent distribution"},
            "reduction": "vocabulary sum; per-case explicit trajectory sum or masked-token/episode mean"}


def softmax(z):
    offset = max(z)
    weights = [math.exp(v - offset) for v in z]
    total = math.fsum(weights)
    return [v / total for v in weights]


def sigmoid(z):
    return 1 / (1 + math.exp(-z))


def logit(p):
    return math.log(p / (1 - p))


def kl(q, p):
    return math.fsum(a * math.log(a / b) for a, b in zip(q, p))


def entropy(c):
    return -math.fsum(a * math.log(a) for a in c)


def bern_kl(p, r):
    return p * math.log(p / r) + (1 - p) * math.log((1 - p) / (1 - r))


def scores(c):
    return [[float(i == j) - c[j] for j in range(len(c))] for i in range(len(c))]


def add(x, y):
    return [a + b for a, b in zip(x, y)]


def weighted_score(c, coeff):
    s = scores(c)
    return [math.fsum(c[i] * coeff[i] * s[i][j] for i in range(len(c))) for j in range(len(c))]


def pack(value, gradient):
    return {"autograd_objective_value": value, "gradient": gradient}


def support_case(q, p):
    if any(a > 0 and b == 0 for a, b in zip(q, p)):
        return {"status": "infinite", "reason": "comparison_zero_where_sample_positive"}
    active = [(a, b) for a, b in zip(q, p) if a > 0]
    value = math.fsum(a * math.log(a / b) for a, b in active)
    eratio = math.fsum(b for a, b in active)
    return {"status": "finite", "kl": value, "expected_ratio": eratio,
            "k3_mean": value + eratio - 1}


def single(c, o, r, reward, beta, scale, permutation):
    k1 = [math.log(a / b) for a, b in zip(c, r)]
    k2 = [v * v / 2 for v in k1]
    k3 = [b / a - 1 + v for a, b, v in zip(c, r, k1)]
    K, H = kl(c, r), entropy(c)
    full = [a * (v - K) for a, v in zip(c, k1)]
    direct1 = [0.0] * len(c)
    direct3 = [a - b for a, b in zip(c, r)]
    old_grad = [a - b for a, b in zip(c, o)]
    grads = {
        "entropy": pack(H, [-a * (math.log(a) + H) for a in c]),
        "old_k1": pack(kl(o, c), old_grad),
        "old_k3": pack(kl(o, c), old_grad),
        "current_full": pack(K, full),
        "current_direct_k1": pack(K, direct1),
        "current_direct_k3": pack(K, direct3),
    }
    for name, k, direct in [("k1", k1, direct1), ("k3", k3, direct3)]:
        proxy = math.fsum(a * (v + v * math.log(a)) for a, v in zip(c, k))
        grads["current_corrected_" + name] = pack(proxy, add(direct, weighted_score(c, k)))
    mean_reward = math.fsum(a * b for a, b in zip(c, reward))
    reward_grad = [a * (v - mean_reward) for a, v in zip(c, reward)]
    objectives = {}
    for name, ar, ab in [("base", 1, 1), ("scale_both", scale, scale), ("scale_reward_only", scale, 1)]:
        objectives[name] = pack(ar * mean_reward - ab * beta * K,
                               [ar * g - ab * beta * h for g, h in zip(reward_grad, full)])
    return {
        "probabilities": {"old": o, "current": c, "reference": r},
        "values": {"current_reference_kl": K, "reference_current_kl": kl(r, c),
                   "old_current_kl": kl(o, c), "equal_snapshot_old_kl": 0.0,
                   "equal_snapshot_reference_kl": kl(o, r), "entropy": H,
                   "permuted_entropy": entropy(permutation),
                   "permuted_reference_kl": kl(permutation, r),
                   "uniform_reference_kl": math.log(len(c)) - H},
        "estimates": {"k1": k1, "k2": k2, "k3": k3,
                      "mean_k1": math.fsum(a * v for a, v in zip(c, k1)),
                      "mean_k2": math.fsum(a * v for a, v in zip(c, k2)),
                      "mean_k3": math.fsum(a * v for a, v in zip(c, k3))},
        "gradients": grads, "reward_objectives": objectives,
    }


def tree(p, r, o):
    paths = [(1, 1), (1, 0), (0, 1), (0, 0)]
    probs, refs, ratios, sample_scores = [], [], [], []
    for first, second in paths:
        branch = 1 if first else 2
        prob0 = p[0] if first else 1 - p[0]
        prob1 = p[branch] if second else 1 - p[branch]
        ref0 = r[0] if first else 1 - r[0]
        ref1 = r[branch] if second else 1 - r[branch]
        probs.append(prob0 * prob1)
        refs.append(ref0 * ref1)
        l0, l1 = math.log(prob0 / ref0), math.log(prob1 / ref1)
        ratios.append([l0, l1])
        v = [0.0, 0.0, 0.0]
        v[0] = (first - p[0]) * (l0 + l1)
        v[branch] = (second - p[branch]) * l1
        sample_scores.append(v)
    local = [bern_kl(a, b) for a, b in zip(p, r)]
    chain = local[0] + p[0] * local[1] + (1 - p[0]) * local[2]
    local_grad = [a * (1 - a) * (logit(a) - logit(b)) for a, b in zip(p, r)]
    frozen = [local_grad[0], p[0] * local_grad[1], (1 - p[0]) * local_grad[2]]
    extra = p[0] * (1 - p[0]) * (local[1] - local[2])
    full = [frozen[0] + extra, frozen[1], frozen[2]]
    future = [math.fsum(w * s[j] for w, s in zip(probs, sample_scores)) for j in range(3)]
    # Reference is fixed: the expectation of the direct sum of current log-score
    # derivatives is zero; causality then removes each past log-ratio term.
    return {"paths": ["AA", "AB", "BA", "BB"], "current_path_probabilities": probs,
            "reference_path_probabilities": refs, "path_token_log_ratios": ratios,
            "local_kls": local, "sequence_kl": kl(probs, refs), "prefix_chain_kl": chain,
            "old_prefix_value": local[0] + o[0] * local[1] + (1 - o[0]) * local[2],
            "equal_length_token_mean": chain / 2,
            "full": pack(chain, full), "frozen_prefix": pack(chain, frozen),
            "root_prefix_derivative": extra, "future_score_gradient": future}


def layout(d, sentinel):
    p, r = d["current_continue_probability"], d["reference_continue_probability"]
    a, b = d["current_second_A_probability"], d["reference_second_A_probability"]
    first, stop = math.log(p / r), math.log((1 - p) / (1 - r))
    second_a, second_eos = math.log(a / b), math.log((1 - a) / (1 - b))
    values = [[first, second_a], [first, second_eos], [stop, sentinel]]
    rows = [first + second_a, first + second_eos, stop]
    total = math.fsum(rows)
    # This is a uniform finite batch of three paths, NOT probability-weighted KL.
    return {"raw_token_log_ratios": values, "masked_token_log_ratios": [values[0], values[1], [stop, 0.0]],
            "valid_token_count": 5, "episode_count": 3,
            "episode_sum_mean": total / 3, "whole_token_mean": total / 5,
            "per_episode_length_mean": (rows[0] / 2 + rows[1] / 2 + rows[2]) / 3,
            "parameter_gradient": [(2 - 3 * p) / 5, (1 - 2 * a) / 5],
            "log_ratio_cell_gradient": [[.2, .2], [.2, .2], [.2, 0.0]],
            "true_sequence_kl": kl([p*a, p*(1-a), 1-p], [r*b, r*(1-b), 1-r])}


def expected(f):
    s = f["single_prefix"]
    d = f["variable_length_layout"]
    t = f["tree"]
    return {"single": single(s["current"], s["old"], s["reference"], s["reward"], s["beta"],
                             s["reward_and_beta_scale"], s["entropy_permutation"]),
            "support": [support_case(x["q"], x["p"]) for x in f["support_cases"]],
            "tree": tree(t["current_probability_A"], t["reference_probability_A"], t["old_probability_A"]),
            "layout_before": layout(d, d["pad_sentinel_before"]),
            "layout_after": layout(d, d["pad_sentinel_after"]),
            "empty_mask_rejected": True,
            "autograd_call_count": 15}


def finite_differences(f):
    c, r = f["single_prefix"]["current"], f["single_prefix"]["reference"]
    p, tr = f["tree"]["current_probability_A"], f["tree"]["reference_probability_A"]
    h = f["execution_contract"]["finite_difference_step"]
    cases = [("single_full_kl", [math.log(a) for a in c], lambda z: kl(softmax(z), r)),
             ("sequence_full_kl", [logit(a) for a in p],
              lambda z: bern_kl(sigmoid(z[0]), tr[0]) + sigmoid(z[0]) * bern_kl(sigmoid(z[1]), tr[1])
              + (1-sigmoid(z[0])) * bern_kl(sigmoid(z[2]), tr[2]))]
    result = []
    for name, z, fn in cases:
        for j in range(3):
            plus, minus = z.copy(), z.copy()
            plus[j] += h
            minus[j] -= h
            result.append({"target": name, "coordinate": j,
                           "central_difference": (fn(plus) - fn(minus)) / (2 * h)})
    return result


def compare(actual, expected_value, atol=1e-11, path="root"):
    """Compare all fields; forbid silent omissions, extra fields, and nonfinite JSON numbers."""
    if isinstance(expected_value, dict):
        if not isinstance(actual, dict) or set(actual) != set(expected_value):
            raise ValueError(f"field mismatch at {path}")
        for k in expected_value:
            compare(actual[k], expected_value[k], atol, path + "." + k)
    elif isinstance(expected_value, list):
        if not isinstance(actual, list) or len(actual) != len(expected_value):
            raise ValueError(f"array mismatch at {path}")
        for i, (a, b) in enumerate(zip(actual, expected_value)):
            compare(a, b, atol, f"{path}[{i}]")
    elif isinstance(expected_value, bool) or isinstance(expected_value, str):
        if actual != expected_value or type(actual) is not type(expected_value):
            raise ValueError(f"metadata mismatch at {path}")
    elif isinstance(expected_value, (int, float)):
        if isinstance(actual, bool) or not isinstance(actual, (int, float)) or not math.isfinite(actual):
            raise ValueError(f"nonfinite/non-numeric at {path}")
        if not math.isclose(actual, expected_value, rel_tol=0, abs_tol=atol):
            raise ValueError(f"numerical mismatch at {path}: {actual} != {expected_value}")
    elif actual != expected_value:
        raise ValueError(f"value mismatch at {path}")


def difference_records(f, observation):
    result = finite_differences(f)
    for row in result:
        gradients = (observation["single"]["gradients"]["current_full"]["gradient"]
                     if row["target"] == "single_full_kl" else observation["tree"]["full"]["gradient"])
        row["autograd_gradient"] = gradients[row["coordinate"]]
        row["absolute_error"] = abs(row["autograd_gradient"] - row["central_difference"])
    return result


def core_checks(o, e, fd):
    # All independently calculated fields are covered, in addition to the named
    # semantic relationships below. No Torch code is imported to form the oracle.
    compare(o, e, atol=1e-12)
    s, t = o["single"], o["tree"]
    v, k, g = s["values"], s["estimates"], s["gradients"]
    layout, other = o["layout_before"], o["layout_after"]
    records = []
    def near(a, b):
        return abs(a-b) <= 1e-12
    def vec(a, b):
        return len(a) == len(b) and all(near(x,y) for x,y in zip(a,b))
    def record(number, label, condition):
        records.append({"id": f"{number:02d}", "name": label, "passed": bool(condition)})
        if not condition:
            raise ValueError("check failed: " + label)
    K = v["current_reference_kl"]
    c, r, old = (s["probabilities"][x] for x in ["current", "reference", "old"])
    full = g["current_full"]["gradient"]
    record(1, "normalized_named_event_distributions", all(all(x>0 for x in p) and near(sum(p),1) for p in [c,r,old]))
    record(2, "same_old_snapshot_different_reference", near(v["equal_snapshot_old_kl"],0) and v["equal_snapshot_reference_kl"]>1e-6)
    record(3, "kl_direction_changes_value", abs(K-v["reference_current_kl"])>1e-6)
    record(4, "same_entropy_different_reference_kl", near(v["entropy"],v["permuted_entropy"]) and abs(K-v["permuted_reference_kl"])>1e-6)
    record(5, "uniform_reference_entropy_identity_and_gradient", near(v["uniform_reference_kl"],math.log(3)-v["entropy"]) and vec(g["entropy"]["gradient"],e["single"]["gradients"]["entropy"]["gradient"]))
    record(6, "k1_correct_mean", near(k["mean_k1"],K))
    record(7, "k3_correct_mean_and_nonnegative_events", near(k["mean_k3"],K) and min(k["k3"])>=0)
    record(8, "k2_not_exact_kl", abs(k["mean_k2"]-K)>1e-6)
    record(9, "negative_single_k1_not_negative_full_kl", min(k["k1"])<0<K)
    support = o["support"][0]
    record(10, "k3_support_gap", near(support["expected_ratio"],.5) and near(support["kl"]-support["k3_mean"],.5))
    record(11, "missing_comparison_support_is_infinite", o["support"][1]["status"]=="infinite")
    expected_old = [a-b for a,b in zip(c,old)]
    record(12, "fixed_old_k1_k3_gradient", vec(g["old_k1"]["gradient"],expected_old) and vec(g["old_k3"]["gradient"],expected_old))
    record(13, "moving_current_direct_k1_zero_gradient", near(g["current_direct_k1"]["autograd_objective_value"],K) and vec(g["current_direct_k1"]["gradient"],[0,0,0]))
    record(14, "moving_current_direct_k3_wrong_full_gradient", vec(g["current_direct_k3"]["gradient"],[a-b for a,b in zip(c,r)]) and not vec(g["current_direct_k3"]["gradient"],full))
    record(15, "k1_score_correction", vec(g["current_corrected_k1"]["gradient"],full))
    record(16, "k3_score_correction", vec(g["current_corrected_k3"]["gradient"],full))
    record(17, "single_full_kl_three_finite_differences", len(fd[:3])==3 and all(x["target"]=="single_full_kl" and x["absolute_error"]<=2e-8 for x in fd[:3]))
    b=s["reward_objectives"]["base"]; both=s["reward_objectives"]["scale_both"]; only=s["reward_objectives"]["scale_reward_only"]
    record(18, "reward_and_beta_joint_scale", near(both["autograd_objective_value"],7*b["autograd_objective_value"]) and vec(both["gradient"],[7*x for x in b["gradient"]]))
    record(19, "reward_only_changes_tradeoff", not vec(only["gradient"],[7*x for x in b["gradient"]]))
    record(20, "sequence_kl_equals_current_prefix_chain", near(t["sequence_kl"],t["prefix_chain_kl"]) and near(sum(t["current_path_probabilities"]),1))
    record(21, "old_prefix_changes_target", abs(t["old_prefix_value"]-t["sequence_kl"])>1e-6)
    record(22, "current_prefix_derivative", near(t["full"]["gradient"][0]-t["frozen_prefix"]["gradient"][0],t["root_prefix_derivative"]) and abs(t["root_prefix_derivative"])>1e-6 and vec(t["full"]["gradient"][1:],t["frozen_prefix"]["gradient"][1:]))
    record(23, "sequence_full_kl_three_finite_differences", len(fd[3:])==3 and all(x["target"]=="sequence_full_kl" and x["absolute_error"]<=2e-8 for x in fd[3:]))
    record(24, "future_log_ratio_score_full_gradient", vec(t["future_score_gradient"],t["full"]["gradient"]))
    record(25, "fixed_two_action_mean_scale", near(t["equal_length_token_mean"],t["sequence_kl"]/2))
    record(26, "fixed_unequal_length_batch_reductions", near(layout["whole_token_mean"],3/5*layout["episode_sum_mean"]) and abs(layout["episode_sum_mean"]-layout["per_episode_length_mean"])>1e-6)
    record(27, "padding_value_and_gradient_ignored", near(layout["whole_token_mean"],other["whole_token_mean"]) and vec(layout["parameter_gradient"],other["parameter_gradient"]) and layout["log_ratio_cell_gradient"][2][1]==0 and layout["valid_token_count"]==5)
    record(28, "empty_mask_rejected", o["empty_mask_rejected"])
    return records
