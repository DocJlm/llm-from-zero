"""Independent scalar branches and closed-form logit derivatives; stdlib only."""
import math


def scalar(config, mode="correct", probability_shift=None):
    rewards = config["rewards"]
    mean = math.fsum(rewards)/len(rewards)
    denominator = sum(config["lengths"])
    objective, gradient, terms = [], [], []
    for i, (length, reward, p, old, q) in enumerate(zip(config["lengths"], rewards,
            config["current_probabilities"], config["old_training_probabilities"], config["rollout_probabilities"])):
        if probability_shift and i in probability_shift:
            z = math.log(p/(1-p))+probability_shift[i]
            p = 1/(1+math.exp(-z))
        a = reward-mean
        base = q if mode == "collapsed_ratio" else old
        ratio = p/base
        c = 1. if mode == "collapsed_ratio" else old/q
        if mode == "correct":
            c = min(c, config["importance_cap"])
        lo, hi = 1-config["clip_lower"], 1+config["clip_higher"]
        # Derive active branch from sign, not Torch minimum/clamp code.
        inactive = (a > 0 and ratio > hi) or (a < 0 and ratio < lo)
        selected = (hi if a > 0 else lo) if inactive else ratio
        term = c*a*selected
        derivative = 0. if inactive else -c*a*p*(1-p)/base/denominator
        objective.append(length*term)
        gradient.append(length*derivative)
        terms.append({"advantage": a, "ratio": ratio, "correction": c,
                      "objective_per_token": term, "derivative_per_token": derivative,
                      "active_gradient": not inactive and a != 0})
    return {"loss": -math.fsum(objective)/denominator,
            "row_gradient_sums": gradient, "terms": terms, "valid_targets": denominator}


def queue_oracle(groups, batch_groups):
    selected = [g["id"] for g in groups if any(r != g["rewards"][0] for r in g["rewards"])]
    complete = len(selected)//batch_groups*batch_groups
    return {"batches": [selected[i:i+batch_groups] for i in range(0, complete, batch_groups)],
            "remaining": selected[complete:], "selected": selected}
