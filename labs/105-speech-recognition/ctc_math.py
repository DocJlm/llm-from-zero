"""Original CTC teaching arithmetic; no acoustic model or audio inference.

alpha includes the current emission; beta includes strictly future emissions.
This beta convention differs from the inclusive convention in Graves et al.
"""
from itertools import groupby, product
import math
import numpy as np


def collapse(path, blank=0):
    result, previous = [], None
    for label in path:
        if label != previous and label != blank:
            result.append(label)
        previous = label
    return tuple(result)


def minimum_steps(target):
    return len(target) + sum(a == b for a, b in zip(target, target[1:]))


def validate(log_probs, target, input_length=None):
    lp = np.asarray(log_probs, dtype=np.float64)
    if lp.ndim != 2 or lp.shape[0] < 1 or lp.shape[1] < 2:
        raise ValueError("Expected nonempty [time, classes], including blank0")
    if not np.isfinite(lp).all():
        raise ValueError("This example requires finite log probabilities")
    if not np.allclose(np.exp(lp).sum(axis=1), 1, atol=1e-12, rtol=0):
        raise ValueError("Rows must contain normalized log probabilities")
    if any(isinstance(k, (bool, np.bool_)) or
           not isinstance(k, (int, np.integer)) or
           k <= 0 or k >= lp.shape[1] for k in target):
        raise ValueError("Target indices must be integers excluding blank0")
    n = lp.shape[0] if input_length is None else input_length
    if isinstance(n, (bool, np.bool_)) or not isinstance(n, (int, np.integer)):
        raise ValueError("input_length must be an integer")
    if not 1 <= n <= lp.shape[0]:
        raise ValueError("input_length must be within the saved time axis")
    return lp[:n].copy(), tuple(int(k) for k in target)


def logsumexp(values):
    values = list(values)
    largest = max(values, default=-math.inf)
    if largest == -math.inf:
        return -math.inf
    return largest + math.log(math.fsum(math.exp(v - largest) for v in values))


def forward_backward(log_probs, target, input_length=None):
    lp, target = validate(log_probs, target, input_length)
    time, classes = lp.shape
    extended = [0]
    for label in target:
        extended.extend([label, 0])
    states = len(extended)
    alpha = np.full((time, states), -math.inf)
    alpha[0, 0] = lp[0, 0]
    if target:
        alpha[0, 1] = lp[0, target[0]]
    for t in range(1, time):
        for s, label in enumerate(extended):
            incoming = [alpha[t - 1, s]]
            if s >= 1:
                incoming.append(alpha[t - 1, s - 1])
            if s >= 2 and label != 0 and label != extended[s - 2]:
                incoming.append(alpha[t - 1, s - 2])
            alpha[t, s] = logsumexp(incoming) + lp[t, label]
    accepting = [states - 1] if not target else [states - 2, states - 1]
    log_probability = logsumexp(alpha[-1, s] for s in accepting)
    beta = np.full_like(alpha, -math.inf)
    beta[-1, accepting] = 0  # Future empty path has probability one.
    for t in range(time - 2, -1, -1):
        for s in range(states):
            outgoing = [s]
            if s + 1 < states:
                outgoing.append(s + 1)
            if (s + 2 < states and extended[s + 2] != 0
                    and extended[s + 2] != extended[s]):
                outgoing.append(s + 2)
            beta[t, s] = logsumexp(
                lp[t + 1, extended[d]] + beta[t + 1, d] for d in outgoing)
    result = {
        "extended": extended, "alpha_log": alpha, "beta_future_log": beta,
        "log_probability": log_probability, "loss": -log_probability,
        "minimum_steps": minimum_steps(target), "input_length": time,
        "posterior": None, "gradient_logits": None,
    }
    if log_probability == -math.inf:
        return result
    occupancy = np.exp(alpha + beta - log_probability)
    posterior = np.zeros((time, classes))
    for s, label in enumerate(extended):
        posterior[:, label] += occupancy[:, s]
    result.update({
        "posterior": posterior, "gradient_logits": np.exp(lp) - posterior,
        "state_occupancy": occupancy,
        "joint_log_probability_per_time":
            np.array([logsumexp(alpha[t] + beta[t]) for t in range(time)]),
    })
    return result


def enumerate_paths(probabilities, limit=100000):
    """Independent oracle: groupby collapse, no dynamic-programming transitions."""
    p = np.asarray(probabilities, dtype=np.float64)
    if p.shape[1] ** p.shape[0] > limit:
        raise ValueError("Enumeration exceeds this teaching oracle's path limit")
    paths, grouped = [], {}
    for path in product(range(p.shape[1]), repeat=p.shape[0]):
        label = tuple(k for k, _ in groupby(path) if k != 0)
        mass = math.prod(p[t, k] for t, k in enumerate(path))
        paths.append({"path": path, "label": label, "probability": mass})
        grouped.setdefault(label, []).append(mass)
    return paths, {k: math.fsum(v) for k, v in grouped.items()}


def oracle_posterior(paths, target, time, classes):
    selected = [p for p in paths if p["label"] == tuple(target)]
    total = math.fsum(p["probability"] for p in selected)
    result = np.zeros((time, classes))
    for item in selected:
        for t, label in enumerate(item["path"]):
            result[t, label] += item["probability"] / total
    return result


def log_softmax(logits):
    a = np.asarray(logits, dtype=np.float64)
    return a - np.array([logsumexp(row) for row in a])[:, None]
