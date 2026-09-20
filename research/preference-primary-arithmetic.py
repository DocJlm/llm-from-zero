"""Independent standard-library checks of DPO formulas; no model training or upstream execution.

Default prints JSON. --output creates exactly one new file and refuses overwrite.
The source/configuration hashes exclude the report itself to avoid circular provenance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import platform

ROOT = Path(__file__).resolve().parents[1]
BETA = 0.7
FD_STEP = 1e-5


def finite(values):
    if not all(math.isfinite(float(value)) for value in values):
        raise ValueError("All arithmetic inputs must be finite.")


def logsumexp(values):
    if not values:
        raise ValueError("A nonempty sequence is required.")
    finite(values)
    largest = max(values)
    return largest + math.log(math.fsum(math.exp(x - largest) for x in values))


def softmax(values):
    normalizer = logsumexp(values)
    return [math.exp(x - normalizer) for x in values]


def sigmoid(x):
    finite([x])
    if x >= 0:
        return 1 / (1 + math.exp(-x))
    exp_x = math.exp(x)
    return exp_x / (1 + exp_x)


def nll(margin):
    finite([margin])
    return max(-margin, 0.0) + math.log1p(math.exp(-abs(margin)))


def positive_beta(beta):
    finite([beta])
    if beta <= 0:
        raise ValueError("The adopted DPO/Gibbs derivation requires beta > 0.")


def probability_distribution(values):
    finite(values)
    if not values or any(x <= 0 for x in values):
        raise ValueError("This finite-candidate probe requires strictly positive probabilities.")
    if not math.isclose(math.fsum(values), 1.0, abs_tol=1e-12, rel_tol=0):
        raise ValueError("Probabilities must sum to one.")


def kl(p, q):
    probability_distribution(p)
    probability_distribution(q)
    if len(p) != len(q):
        raise ValueError("Probability vectors must have equal length.")
    return math.fsum(x * math.log(x / y) for x, y in zip(p, q))


def objective(p, q, reward, beta):
    positive_beta(beta)
    finite(reward)
    if len(p) != len(reward):
        raise ValueError("Reward and policy lengths differ.")
    return math.fsum(x * r for x, r in zip(p, reward)) - beta * kl(p, q)


def gibbs(q, reward, beta):
    positive_beta(beta)
    probability_distribution(q)
    finite(reward)
    if len(q) != len(reward):
        raise ValueError("Reward and reference lengths differ.")
    unnormalized = [math.log(x) + r / beta for x, r in zip(q, reward)]
    log_z = logsumexp(unnormalized)
    return [math.exp(x - log_z) for x in unnormalized], log_z


def pair(log_pw, log_pl, log_qw, log_ql, beta):
    positive_beta(beta)
    finite([log_pw, log_pl, log_qw, log_ql])
    margin = beta * ((log_pw - log_qw) - (log_pl - log_ql))
    factor = -beta * sigmoid(-margin)
    return {"margin": margin, "loss": nll(margin), "d_loss_d_log_pw": factor,
            "d_loss_d_log_pl": -factor}


def difference(function, value, step=FD_STEP):
    return (function(value + step) - function(value - step)) / (2 * step)


def close(actual, expected, tolerance=2e-9):
    if not math.isclose(actual, expected, rel_tol=tolerance, abs_tol=tolerance):
        raise AssertionError((actual, expected, tolerance))


def rejects(function):
    try:
        function()
    except ValueError:
        return
    raise AssertionError("Expected ValueError.")


def sequence_scores(logits, labels):
    if not logits or len(logits) != len(labels):
        raise ValueError("Nonempty, matching sequence batches are required.")
    scores, counts = [], []
    for rows, targets in zip(logits, labels):
        if len(rows) != len(targets) or len(rows) < 2:
            raise ValueError("Logits and labels require equal T >= 2.")
        if not rows[0] or any(len(row) != len(rows[0]) for row in rows):
            raise ValueError("Vocabulary width must be positive and constant.")
        terms = []
        for time in range(len(rows) - 1):
            target = targets[time + 1]
            finite(rows[time])
            if target == -100:
                continue
            if type(target) is not int or not 0 <= target < len(rows[time]):
                raise ValueError("Labels must be integer token IDs or -100.")
            terms.append(rows[time][target] - logsumexp(rows[time]))
        if not terms:
            raise ValueError("A response must have at least one effective shifted target.")
        scores.append(math.fsum(terms))
        counts.append(len(terms))
    return scores, counts


def tensor_fixture():
    # Four original sequences, order chosen0/chosen1/rejected0/rejected1.
    # ID 0 is EOS. Labels alone select supervision; the fixture prescribes logits,
    # not a causal model or real tokenizer, so no attention operation is asserted.
    labels = [[-100, -100, 1, 2, 0], [-100, 2, 3, 0, -100],
              [-100, -100, 3, 0, -100], [-100, 1, 0, -100, -100]]
    policy = [[[(11 * (b + 1) + 7 * (t + 2) + 5 * (v + 3)) % 19 / 8 - 9 / 8
                + 0.03 * b * (v - 1) for v in range(4)] for t in range(5)] for b in range(4)]
    reference = [[[(3 * b + 2 * t + 7 * v) % 13 / 9 - 6 / 9
                   for v in range(4)] for t in range(5)] for b in range(4)]
    return policy, reference, labels


def tensor_loss(logits, reference_logps, labels):
    scores, counts = sequence_scores(logits, labels)
    pairs = [pair(scores[i], scores[i + 2], reference_logps[i], reference_logps[i + 2], BETA)
             for i in range(2)]
    return math.fsum(item["loss"] for item in pairs) / len(pairs), pairs, scores, counts


def tensor_gradient(logits, reference_logps, labels):
    _, pairs, _, _ = tensor_loss(logits, reference_logps, labels)
    gradient = [[[0.0] * 4 for _ in range(5)] for _ in range(4)]
    coefficients = [item["d_loss_d_log_pw"] / 2 for item in pairs]
    coefficients += [item["d_loss_d_log_pl"] / 2 for item in pairs]
    for b in range(4):
        for t in range(4):
            target = labels[b][t + 1]
            if target == -100:
                continue
            probabilities = softmax(logits[b][t])
            gradient[b][t] = [coefficients[b] * ((v == target) - probabilities[v])
                              for v in range(4)]
    return gradient


def run():
    # Finite response set. Gibbs identity is algebraic, not an optimizer run.
    q, reward, beta = [0.2, 0.3, 0.5], [1.2, -0.4, 0.3], BETA
    star, log_z = gibbs(q, reward, beta)
    shifted, shifted_log_z = gibbs(q, [r + 7 for r in reward], beta)
    for actual, expected in zip(shifted, star):
        close(actual, expected)
    close(shifted_log_z, log_z + 7 / beta)
    canonical = [beta * math.log(p / r) for p, r in zip(star, q)]
    canonical_z = math.fsum(r * math.exp(c / beta) for r, c in zip(q, canonical))
    close(canonical_z, 1)
    gap_rows = []
    for candidate in ([0.3, 0.4, 0.3], [0.1, 0.1, 0.8], star):
        gap = objective(star, q, reward, beta) - objective(candidate, q, reward, beta)
        expected = beta * kl(candidate, star)
        close(gap, expected)
        gap_rows.append({"policy": candidate, "objective_gap": gap, "beta_kl_to_star": expected})
    bt_original = sigmoid(reward[0] - reward[1])
    bt_reparameterized = sigmoid(beta * (math.log(star[0] / q[0]) - math.log(star[1] / q[1])))
    close(bt_original, bt_reparameterized)
    rejects(lambda: gibbs([0.0, 0.5, 0.5], reward, beta))
    rejects(lambda: gibbs(q, reward, 0))
    rejects(lambda: gibbs(q, reward, float("nan")))

    # Nonzero margin explicitly distinguishes sigma(m) from sigma(-m).
    args = [math.log(0.4), math.log(0.15), math.log(0.2), math.log(0.3)]
    scalar = pair(*args, beta)
    fd_pw = difference(lambda x: pair(x, *args[1:], beta)["loss"], args[0])
    fd_pl = difference(lambda x: pair(args[0], x, args[2], args[3], beta)["loss"], args[1])
    close(fd_pw, scalar["d_loss_d_log_pw"])
    close(fd_pl, scalar["d_loss_d_log_pl"])
    appendix_final_coefficient = -beta * sigmoid(scalar["margin"])
    appendix_eq21_fd = difference(lambda x: nll(-pair(x, *args[1:], beta)["margin"]), args[0])
    close(appendix_eq21_fd, beta * sigmoid(scalar["margin"]))
    assert abs(appendix_final_coefficient - fd_pw) > 0.1
    scalar.update(fd_log_pw=fd_pw, fd_log_pl=fd_pl,
                  appendix_final_coefficient=appendix_final_coefficient,
                  appendix_eq21_derivative=appendix_eq21_fd)
    extremes = []
    for margin in (-1000.0, -2.0, 0.0, 2.0, 1000.0):
        loss, derivative = nll(margin), -sigmoid(-margin)
        assert math.isfinite(loss) and math.isfinite(derivative)
        extremes.append({"margin": margin, "loss": loss, "d_loss_d_margin": derivative})
    close(nll(-1000), 1000)
    close(nll(0), math.log(2))
    for tiny in (1e-3, 1e-6, 1e-9):
        value = pair(*args, tiny)
        assert abs(value["d_loss_d_log_pw"]) <= tiny

    # One real scalar gradient descent update on three tied logits.
    # This is a constructed probability model, not a trained language model.
    def path(theta):
        probabilities = softmax([-theta, -3 * theta, 0.0])
        stats = pair(math.log(probabilities[0]), math.log(probabilities[1]),
                     math.log(1 / 3), math.log(1 / 3), 1.0)
        return probabilities, stats["loss"]
    theta = 1.0
    analytic_theta_grad = -2 * sigmoid(-2 * theta)
    close(difference(lambda x: path(x)[1], theta), analytic_theta_grad)
    next_theta = theta - 0.5 * analytic_theta_grad
    before, loss_before = path(theta)
    after, loss_after = path(next_theta)
    assert after[0] < before[0] and after[1] < before[1] and loss_after < loss_before

    # A valid prefix-tree example, including deterministic EOS (probability 1).
    # First-token A/B/rest probabilities are policy .4/.3/.3, ref .2/.1/.7.
    # After A, second-token success has probability policy .9 / ref .5.
    pw, qw, pl, ql = [.4, .9, 1.0], [.2, .5, 1.0], [.3, 1.0], [.1, 1.0]
    chosen_log_ratio = math.fsum(math.log(a / b) for a, b in zip(pw, qw))
    rejected_log_ratio = math.fsum(math.log(a / b) for a, b in zip(pl, ql))
    sum_margin = chosen_log_ratio - rejected_log_ratio
    mean_margin = chosen_log_ratio / len(pw) - rejected_log_ratio / len(pl)
    assert sum_margin > 0 > mean_margin

    logits, reference, labels = tensor_fixture()
    reference_scores, _ = sequence_scores(reference, labels)
    loss, pair_details, scores, counts = tensor_loss(logits, reference_scores, labels)
    analytic = tensor_gradient(logits, reference_scores, labels)
    max_error, checked, zero_positions = 0.0, 0, []
    for b in range(4):
        for t in range(5):
            row_ignored = t == 4 or labels[b][t + 1] == -100
            if row_ignored:
                zero_positions.append([b, t])
            for v in range(4):
                original = logits[b][t][v]
                logits[b][t][v] = original + FD_STEP
                plus = tensor_loss(logits, reference_scores, labels)[0]
                logits[b][t][v] = original - FD_STEP
                minus = tensor_loss(logits, reference_scores, labels)[0]
                logits[b][t][v] = original
                numerical = (plus - minus) / (2 * FD_STEP)
                max_error = max(max_error, abs(numerical - analytic[b][t][v]))
                close(numerical, analytic[b][t][v])
                if row_ignored:
                    assert numerical == analytic[b][t][v] == 0
                checked += 1
    assert counts == [3, 3, 2, 2]
    assert any(abs(g) > 0 for g in analytic[0][1])  # first chosen response token
    assert any(abs(g) > 0 for g in analytic[0][3])  # EOS, distinct from padding
    equal_loss = tensor_loss(reference, reference_scores, labels)[0]
    close(equal_loss, math.log(2))
    rejects(lambda: sequence_scores([logits[0]], [[-100] * 5]))
    rejects(lambda: sequence_scores([logits[0]], [[-100, -100, 1.0, 2, 0]]))

    # Four pairs and a shared scalar; unequal 3+1 microbatch means need pair weights.
    slopes, offsets, value = [1.0, -0.5, 2.0, 0.25], [-1.0, 0.2, 2.0, -0.7], 0.3
    def losses_at(x):
        return [nll(beta * (a * x + b)) for a, b in zip(slopes, offsets)]
    losses = losses_at(value)
    gradients = [-beta * a * sigmoid(-beta * (a * value + b)) for a, b in zip(slopes, offsets)]
    full_loss = math.fsum(losses) / 4
    full_grad = math.fsum(gradients) / 4
    weighted_loss = 3 / 4 * (math.fsum(losses[:3]) / 3) + 1 / 4 * losses[3]
    weighted_grad = 3 / 4 * (math.fsum(gradients[:3]) / 3) + 1 / 4 * gradients[3]
    wrong_loss = .5 * (math.fsum(losses[:3]) / 3 + losses[3])
    wrong_grad = .5 * (math.fsum(gradients[:3]) / 3 + gradients[3])
    close(full_loss, weighted_loss)
    close(full_grad, weighted_grad)
    close(full_grad, difference(lambda x: math.fsum(losses_at(x)) / 4, value))
    assert abs(wrong_grad - full_grad) > 1e-3

    # Code-like floor slicing, reproduced independently without importing upstream.
    indices = list(range(5))
    floor_chunks = [indices[(len(indices) // 2) * i:(len(indices) // 2) * (i + 1)] for i in range(2)]
    assert floor_chunks == [[0, 1], [2, 3]] and 4 not in sum(floor_chunks, [])
    # EOS can be removed by the exact documented truncation order.
    response_with_eos = [10, 11, 12, 0]
    truncated = response_with_eos[:5 - 3]
    assert truncated == [10, 11] and 0 not in truncated

    sources = [Path(__file__), ROOT / "research/manifests/preference-primary-dpo-v3.json",
               ROOT / "research/manifests/preference-primary-code.json"]
    return {
        "kind": "independent standard-library mechanism arithmetic, not language-model training",
        "python": platform.python_version(), "dtype": "Python binary64 float", "random_sampling": False,
        "sources": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        "gibbs": {"reference": q, "reward": reward, "beta": beta, "optimal_policy": star, "log_z": log_z,
                  "canonical_reward": canonical, "canonical_z": canonical_z, "objective_gaps": gap_rows,
                  "bt_probability": bt_original, "reparameterized_bt": bt_reparameterized},
        "paper_gradient_comparison": scalar, "margin_extremes": extremes,
        "chosen_probability_decline": {"logits": "[-theta,-3*theta,0]", "reference": [1/3]*3,
            "theta": theta, "theta_gradient": analytic_theta_grad, "learning_rate": .5, "next_theta": next_theta,
            "probabilities_before": before, "probabilities_after": after, "loss_before": loss_before, "loss_after": loss_after},
        "sum_vs_length_mean": {"policy_chosen_token_probs": pw, "reference_chosen_token_probs": qw,
            "policy_rejected_token_probs": pl, "reference_rejected_token_probs": ql,
            "sum_margin_beta1": sum_margin, "mean_margin_beta1": mean_margin,
            "sum_loss_beta1": nll(sum_margin), "mean_loss_beta1": nll(mean_margin)},
        "sequence_logits": {"shape": [4,5,4], "beta": beta, "policy": logits, "reference": reference, "labels": labels,
            "effective_response_tokens": counts, "policy_sequence_logps": scores, "reference_sequence_logps": reference_scores,
            "pair_details": pair_details, "pair_mean_loss": loss, "gradients": analytic, "fd_step": FD_STEP,
            "fd_coordinates": checked, "fd_max_absolute_error": max_error, "zero_gradient_logit_rows": zero_positions,
            "scope": "Prescribed logits, no tokenizer/model/attention execution; reference constants are not updated."},
        "unequal_microbatches": {"pair_slopes": slopes, "pair_offsets": offsets, "parameter": value, "beta": beta,
            "pair_losses": losses, "pair_gradients": gradients, "split": [3,1], "full_loss": full_loss,
            "weighted_loss": weighted_loss, "incorrect_equal_batch_loss": wrong_loss, "full_gradient": full_grad,
            "weighted_gradient": weighted_grad, "incorrect_equal_batch_gradient": wrong_grad},
        "source_boundaries": {"floor_chunk_input": indices, "floor_chunks": floor_chunks, "dropped_index": 4,
            "response_before_truncation": response_with_eos, "response_after_truncation": truncated,
            "scope": "Independent miniature reproductions of arithmetic rules, not execution of original trainer/data loader."},
        "paper_counts": {"sentiment_prompts": 25000, "responses_per_prompt": 4, "pairs_per_prompt": math.comb(4,2),
            "pair_instances": 25000*math.comb(4,2), "retained_volunteers": 24, "judgments_before_ties": 24*25,
            "by_condition_before_ties": [275,200,125], "by_condition_non_tie": [272,199,122], "ties": 7},
        "checks": ["finite Gibbs optimum / objective gap", "reward prompt-shift invariance / canonical Z",
            "BT substitution", "reference positivity / beta / finite-input rejection", "nonzero-margin scalar differences",
            "paper A4 Eq21 derivative and incompatible final coefficient", "stable ±1000 margins",
            "one actual scalar update with chosen probability decreasing", "valid prefix-tree sum/mean reversal",
            "all 80 prescribed-logit coordinate differences", "prompt/padding/last-row zero gradients and first answer/EOS nonzero",
            "identical policy/reference loss", "empty/float-label rejection", "unequal pair-weighted microbatch gradient",
            "floor-slicing dropped tail", "EOS-after-truncation counterexample", "paper sample-count recomputation"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = run()
    payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
        print(json.dumps({"output": str(args.output.resolve()), "sha256": hashlib.sha256(payload.encode()).hexdigest(),
                          "fd_coordinates": report["sequence_logits"]["fd_coordinates"],
                          "fd_max_error": report["sequence_logits"]["fd_max_absolute_error"]}))
    else:
        print(payload, end="")


if __name__ == "__main__":
    main()
