"""Bounded author calculations for conditioning, duration and supervision.

This module contains no acoustic model, waveform generator or upstream TTS code.
"""
import math
from numbers import Integral, Real

import numpy as np


def finite_array(value, ndim, name):
    try:
        raw = np.asarray(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a rectangular numeric array") from exc
    if raw.ndim != ndim or raw.dtype.kind not in "iuf":
        raise ValueError(f"{name} must have {ndim} numeric axes (not bool/complex/text)")
    result = raw.astype(np.float64)
    if not np.isfinite(result).all():
        raise ValueError(f"{name} must contain only finite values")
    return result


def finite_scalar(value, name, positive=False):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number, not bool")
    value = float(value)
    if not math.isfinite(value) or (positive and value <= 0):
        raise ValueError(f"{name} must be finite" + (" and positive" if positive else ""))
    return value


def integer_list(values, count, name, maximum=None):
    if (not isinstance(values, (list, tuple, np.ndarray)) or
            (isinstance(values, np.ndarray) and values.ndim != 1) or len(values) != count):
        raise ValueError(f"{name} must have one integer per declared item")
    result = []
    for x in values:
        if isinstance(x, (bool, np.bool_)) or not isinstance(x, Integral) or x < 0:
            raise ValueError(f"{name} must contain nonnegative non-bool integers")
        if maximum is not None and x > maximum:
            raise ValueError(f"{name} exceeds the stored time dimension")
        result.append(int(x))
    return result


def mixture_weights(values, count):
    weights = finite_array(values, 1, "weights")
    if len(weights) != count or np.any(weights < 0) or abs(float(weights.sum()) - 1) > 1e-12:
        raise ValueError("weights must be nonnegative, matched and sum to one")
    return weights


def conditional_mse(targets, predictions, weights):
    target = finite_array(targets, 2, "targets")
    prediction = finite_array(predictions, 2, "predictions")
    if target.shape != prediction.shape or min(target.shape) == 0:
        raise ValueError("targets and predictions require the same nonempty shape")
    w = mixture_weights(weights, len(target))
    with np.errstate(over="raise", invalid="raise"):
        per_target = np.mean((prediction - target) ** 2, axis=1)
    return {"per_target_loss": per_target, "per_target_elements": target.shape[1],
            "weighted_loss": float(w @ per_target)}


def gaussian_mixture_logpdf(x, means, standard_deviations, weights):
    """A Gaussian teaching example, not Tacotron2's logistic mixture."""
    x = finite_scalar(x, "query")
    mu = finite_array(means, 1, "means")
    sigma = finite_array(standard_deviations, 1, "standard deviations")
    if len(mu) == 0 or mu.shape != sigma.shape or np.any(sigma <= 0):
        raise ValueError("means and positive standard deviations must match")
    w = mixture_weights(weights, len(mu))
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        component_logpdf = -.5 * math.log(2 * math.pi) - np.log(sigma) - .5 * ((x - mu) / sigma) ** 2
    joint = np.full(len(mu), -np.inf, dtype=np.float64)
    positive = w > 0
    joint[positive] = component_logpdf[positive] + np.log(w[positive])
    maximum = float(np.max(joint))
    logpdf = maximum + math.log(float(np.exp(joint - maximum).sum()))
    return {"query": x, "component_logpdf": component_logpdf,
            "weighted_component_logpdf": joint, "logpdf": logpdf}


def expand_duration(features, durations, max_frames=64):
    h = finite_array(features, 2, "features")
    if min(h.shape) == 0:
        raise ValueError("features need at least one item and one feature dimension")
    if isinstance(max_frames, (bool, np.bool_)) or not isinstance(max_frames, Integral) or not 0 < max_frames <= 64:
        raise ValueError("max_frames must be an integer in 1..64")
    d = integer_list(durations, len(h), "durations")
    total = sum(d)  # Python integers; check before allocating the repeat matrix.
    if total > max_frames:
        raise ValueError("expanded sequence exceeds the teaching frame budget")
    ids = np.repeat(np.arange(len(h)), d)
    repeat = np.zeros((total, len(h)), dtype=np.float64)
    repeat[np.arange(total), ids] = 1
    boundaries = np.cumsum([0] + d)
    return {"features": h, "durations": d, "frames": total, "frame_ids": ids,
            "intervals": np.column_stack((boundaries[:-1], boundaries[1:])),
            "repeat_matrix": repeat, "expanded": repeat @ h}


def duration_loss_gradient(features, durations, target):
    expanded = expand_duration(features, durations)
    target = finite_array(target, 2, "target")
    if target.shape != expanded["expanded"].shape:
        raise ValueError("target must match the complete expanded sequence")
    count = target.size
    if not count:
        return {"loss": None, "gradient": None, "valid_elements": 0,
                "reason": "no_valid_elements", "expanded": expanded}
    delta = expanded["expanded"] - target
    with np.errstate(over="raise", invalid="raise"):
        loss = float(np.sum(delta ** 2) / count)
        gradient = expanded["repeat_matrix"].T @ (2 * delta / count)
    return {"loss": loss, "gradient": gradient, "valid_elements": count,
            "reason": "defined", "expanded": expanded}


def masked_mse(prediction, target, lengths):
    p = finite_array(prediction, 3, "prediction")
    y = finite_array(target, 3, "target")
    if p.shape != y.shape or p.shape[0] == 0 or p.shape[2] == 0:
        raise ValueError("prediction and target need equal B,T,D shape with positive B,D")
    lengths = integer_list(lengths, len(p), "lengths", maximum=p.shape[1])
    mask = np.arange(p.shape[1])[None, :] < np.array(lengths)[:, None]
    delta = np.where(mask[:, :, None], p - y, 0.)
    with np.errstate(over="raise", invalid="raise"):
        numerators = np.sum(delta ** 2, axis=(1, 2))
        unmasked = float(np.mean((p - y) ** 2)) if p.size else None
    denominators = np.array(lengths) * p.shape[2]
    count = int(denominators.sum())
    nonempty = denominators > 0
    sample_losses = [float(a / n) if n else None for a, n in zip(numerators, denominators)]
    return {"shape": p.shape, "lengths": lengths, "mask": mask,
            "per_sample_numerators": numerators, "per_sample_denominators": denominators,
            "per_sample_losses": sample_losses, "numerator": float(numerators.sum()),
            "valid_elements": count, "loss": float(numerators.sum() / count) if count else None,
            "gradient": 2 * delta / count if count else None,
            "macro_nonempty": float(np.mean(numerators[nonempty] / denominators[nonempty])) if nonempty.any() else None,
            "macro_included": int(nonempty.sum()), "macro_excluded_empty": int((~nonempty).sum()),
            "masked_numerator_over_storage": float(numerators.sum() / p.size) if p.size else None,
            "unmasked_storage_mean": unmasked,
            "reason": "defined" if count else "no_valid_elements"}


def round_durations(values, alpha=1.0):
    linear = finite_array(values, 1, "linear durations")
    alpha = finite_scalar(alpha, "alpha", positive=True)
    if not len(linear) or np.any(linear < 0):
        raise ValueError("linear durations must be nonempty and nonnegative")
    with np.errstate(over="raise", invalid="raise"):
        scaled = linear * alpha
    # Our explicit nonnegative half-up policy, not a claim about upstream FS2.
    rounded = [math.floor(float(x) + .5) for x in scaled]
    if sum(rounded) > 64:
        raise ValueError("rounded sequence exceeds the teaching frame budget")
    return {"scaled": scaled, "half_up": rounded, "total": sum(rounded),
            "ties_to_even": np.rint(scaled).astype(np.int64),
            "policy": "author_nonnegative_half_up"}


def pitch_conditions(f0, voiced, multiplier=1.0):
    multiplier = finite_scalar(multiplier, "multiplier", positive=True)
    if not isinstance(f0, (list, tuple)) or not f0 or not isinstance(voiced, (list, tuple)) or len(f0) != len(voiced):
        raise ValueError("f0 and voiced must be matched nonempty lists")
    values, indices = [], []
    for i, (frequency, flag) in enumerate(zip(f0, voiced)):
        if not isinstance(flag, (bool, np.bool_)):
            raise ValueError("voiced flags must be boolean")
        if flag:
            values.append(finite_scalar(frequency, "voiced F0", positive=True))
            indices.append(i)
        elif frequency is not None:
            raise ValueError("unvoiced F0 must be explicitly None")
    scaled = [None] * len(f0)
    for i, value in zip(indices, values):
        scaled[i] = finite_scalar(value * multiplier, "scaled F0", positive=True)
    interpolated = np.interp(np.arange(len(f0)), indices, values) if indices else None
    return {"input_hz": list(f0), "voiced": list(voiced), "scaled_hz": scaled,
            "interpolated_hz": interpolated, "semitones": 12 * math.log2(multiplier),
            "interpolation_status": "algorithm_input_only" if indices else "unobserved"}


def energy_definitions(magnitudes):
    a = finite_array(magnitudes, 1, "magnitudes")
    if not len(a) or np.any(a < 0):
        raise ValueError("magnitudes must be nonempty and nonnegative")
    with np.errstate(over="raise", invalid="raise"):
        squared = float(a @ a)
    return {"amplitude_l2": math.sqrt(squared), "sum_squared": squared,
            "mean_squared": squared / len(a)}


def authored_recurrence(target, initial=0., increment=.8, teacher_forcing=False):
    target = finite_array(target, 1, "target")
    if not 0 < len(target) <= 64:
        raise ValueError("recurrence requires 1..64 target positions")
    previous = finite_scalar(initial, "initial")
    increment = finite_scalar(increment, "increment")
    inputs, outputs, provenance = [], [], []
    for t, truth in enumerate(target):
        inputs.append(previous)
        provenance.append("initial" if t == 0 else "reference_previous" if teacher_forcing else "predicted_previous")
        prediction = finite_scalar(previous + increment, "prediction")
        outputs.append(prediction)
        previous = float(truth) if teacher_forcing else prediction
    return {"inputs": inputs, "input_provenance": provenance, "outputs": outputs,
            "mse": float(np.mean((np.array(outputs) - target) ** 2))}


def stop_trace(probabilities, threshold=.5, max_steps=3):
    p = finite_array(probabilities, 1, "stop probabilities")
    threshold = finite_scalar(threshold, "threshold")
    if not 0 <= threshold <= 1 or np.any((p < 0) | (p > 1)):
        raise ValueError("probabilities and threshold must be within [0,1]")
    if isinstance(max_steps, (bool, np.bool_)) or not isinstance(max_steps, Integral) or not 1 <= max_steps <= len(p):
        raise ValueError("max_steps must be an integer within the supplied trace")
    for i in range(max_steps):
        if p[i] > threshold:
            return {"state": "completed", "reason": "strict_threshold_exceeded",
                    "stop_index": i, "frames_consumed": i + 1}
    return {"state": "truncated", "reason": "step_budget",
            "stop_index": None, "frames_consumed": int(max_steps)}
