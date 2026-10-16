"""Original finite-table arithmetic for Lab106 A2; no audio/model execution.

Public grids and source coordinates use None for absent cells. Numeric batch
labels use -1 only at invalid storage cells, always accompanied by a bool mask.
No function reads the authored fixture's expected fields.
"""
import math

import numpy as np


def _integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be a non-bool integer in [{low}, {high}]")
    return value


def _layout(frames, codebooks, cardinality, delays):
    _integer(frames, 0, 64, "frames")
    _integer(codebooks, 1, 8, "codebooks")
    _integer(cardinality, 2, 256, "cardinality")
    if not isinstance(delays, list) or len(delays) != codebooks:
        raise ValueError("delays must be a list with one item per codebook")
    for d in delays:
        _integer(d, 0, 4, "delay")
    if delays[0] != 0:
        raise ValueError("the first codebook must have zero delay in v1")
    return frames + max(delays) if frames else 0


def schedule(table, delays, codebooks, cardinality):
    """Place each original ID at s=t+delay[q], retaining both source axes."""
    if not isinstance(table, list):
        raise ValueError("table must be a list of rows")
    T = len(table)
    S = _layout(T, codebooks, cardinality, delays)
    for row in table:
        if not isinstance(row, list) or len(row) != codebooks:
            raise ValueError("table must be rectangular with codebooks columns")
        for value in row:
            _integer(value, 0, cardinality - 1, "codec ID")
    grid = [[None] * codebooks for _ in range(S)]
    source_t = [[None] * codebooks for _ in range(S)]
    source_q = [[None] * codebooks for _ in range(S)]
    valid = np.zeros((S, codebooks), dtype=bool)
    for t, row in enumerate(table):
        for q, value in enumerate(row):
            s = t + delays[q]
            grid[s][q] = value
            source_t[s][q], source_q[s][q] = t, q
            valid[s, q] = True
    ready = [t + max(delays) for t in range(T)]
    return {
        "status": "complete" if T else "empty",
        "frames": T, "codebooks": codebooks, "rows": S,
        "grid": grid, "valid": valid, "source_t": source_t, "source_q": source_q,
        "valid_count": int(valid.sum()), "storage_count": int(valid.size),
        "ready_rows": ready, "nominal_ready_ms": [(s + 1) * 80 for s in ready],
    }


def restore(grid, frames, delays, codebooks, cardinality):
    """Reject missing/extra/invalid cells before recovering the physical table."""
    S = _layout(frames, codebooks, cardinality, delays)
    if not isinstance(grid, list) or len(grid) != S:
        raise ValueError("generated grid has the wrong number of rows")
    for s, row in enumerate(grid):
        if not isinstance(row, list) or len(row) != codebooks:
            raise ValueError("generated grid has the wrong number of columns")
        for q, value in enumerate(row):
            if 0 <= s - delays[q] < frames:
                _integer(value, 0, cardinality - 1, "valid generated codec ID")
            elif value is not None:
                raise ValueError("invalid generated cells must contain None")
    return [[grid[t + delays[q]][q] for q in range(codebooks)]
            for t in range(frames)]


def missing_coordinates(frames, delays, codebooks, cardinality, rows_seen):
    """Which original cells have not arrived after a prefix of generated rows?"""
    S = _layout(frames, codebooks, cardinality, delays)
    _integer(rows_seen, 0, S, "rows_seen")
    return [[t, q] for t in range(frames) for q in range(codebooks)
            if t + delays[q] >= rows_seen]


def dependency_mask(valid):
    """Target ranks are rows, source ranks are columns; no self/forward edges."""
    v = np.asarray(valid)
    if v.dtype != np.bool_ or v.ndim != 2 or not 1 <= v.shape[1] <= 8 or v.shape[0] > 68:
        raise ValueError("valid must be a bool [rows<=68, 1<=codebooks<=8] array")
    flat = v.reshape(-1)
    return (flat[:, None] & flat[None, :]
            & np.tril(np.ones((flat.size, flat.size), dtype=bool), k=-1))


def embedding_sums(grid, tables):
    """Sum embeddings of already completed rows; None makes no contribution."""
    embeddings = np.asarray(tables, dtype=np.float64)
    if (embeddings.ndim != 3 or not 1 <= embeddings.shape[0] <= 8
            or not 2 <= embeddings.shape[1] <= 256 or embeddings.shape[2] < 1
            or not np.isfinite(embeddings).all()):
        raise ValueError("embedding tables must be finite [K,V,H] arrays")
    if not isinstance(grid, list):
        raise ValueError("grid must be a list")
    K, V, H = embeddings.shape
    sums = np.zeros((len(grid), H), dtype=np.float64)
    for s, row in enumerate(grid):
        if not isinstance(row, list) or len(row) != K:
            raise ValueError("grid row does not match embedding codebooks")
        for q, value in enumerate(row):
            if value is not None:
                _integer(value, 0, V - 1, "embedding ID")
                sums[s] += embeddings[q, value]
    return sums


def batch_tables(tables, delays, codebooks, cardinality):
    """Storage -1 is an explicit numeric encoding of None, never a codec ID."""
    if not isinstance(tables, list) or not tables:
        raise ValueError("provide at least one table, including [] for an empty sample")
    scheduled = [schedule(t, delays, codebooks, cardinality) for t in tables]
    S = max(x["rows"] for x in scheduled)
    labels = np.full((len(tables), S, codebooks), -1, dtype=np.int64)
    valid = np.zeros(labels.shape, dtype=bool)
    for b, item in enumerate(scheduled):
        for s, row in enumerate(item["grid"]):
            for q, value in enumerate(row):
                if value is not None:
                    labels[b, s, q] = value
                    valid[b, s, q] = True
    return {"labels": labels, "valid": valid, "scheduled": scheduled}


def masked_ce(logits, labels, valid):
    """Stable micro CE with exact gradient; report nonempty-sample macro too.

    Reject nonfinite logits even in invalid storage. Work only on selected
    positions so the loss never relies on zero times NaN. An all-empty target
    has no mean and no gradient, represented by None rather than zero.
    """
    z = np.asarray(logits, dtype=np.float64)
    y, mask = np.asarray(labels), np.asarray(valid)
    if (z.ndim != 4 or not 2 <= z.shape[-1] <= 256 or not np.isfinite(z).all()):
        raise ValueError("logits must be finite [batch,rows,codebooks,V] with 2<=V<=256")
    if (y.shape != z.shape[:-1] or mask.shape != y.shape
            or mask.dtype != np.bool_ or not np.issubdtype(y.dtype, np.integer)):
        raise ValueError("integer labels and bool valid must match logits position axes")
    if np.any(y[~mask] != -1):
        raise ValueError("invalid label storage must be -1 with valid=False")
    if np.any((y[mask] < 0) | (y[mask] >= z.shape[-1])):
        raise ValueError("valid target ID out of vocabulary")
    counts = mask.sum(axis=(1, 2))
    count = int(counts.sum())
    included = int(np.count_nonzero(counts))
    result = {
        "status": "complete" if count else "empty", "valid_count": count,
        "storage_count": int(mask.size), "sample_valid_counts": counts,
        "macro_included": included, "macro_excluded_empty": len(counts) - included,
        "loss": None, "macro_nonempty": None, "gradient": None,
        "nll_sum": 0.0, "sample_nll_sums": np.zeros(len(counts)),
        "sample_means": [None] * len(counts),
        "wrong_storage_denominator_diagnostic": None,
    }
    if count == 0:
        return result
    active = z[mask]
    shifted = active - active.max(axis=1, keepdims=True)
    weights = np.exp(shifted)
    totals = weights.sum(axis=1, keepdims=True)
    probabilities = weights / totals
    targets = y[mask]
    nll = np.log(totals[:, 0]) - shifted[np.arange(count), targets]
    position_nll = np.zeros(mask.shape, dtype=np.float64)
    position_nll[mask] = nll
    sums = position_nll.sum(axis=(1, 2))
    means = [float(s / n) if n else None for s, n in zip(sums, counts)]
    active_gradient = probabilities.copy()
    active_gradient[np.arange(count), targets] -= 1
    gradient = np.zeros(z.shape, dtype=np.float64)
    gradient[mask] = active_gradient / count
    result.update(
        loss=float(nll.sum() / count), macro_nonempty=float(np.mean([m for m in means if m is not None])),
        gradient=gradient, nll_sum=float(nll.sum()), sample_nll_sums=sums, sample_means=means,
        wrong_storage_denominator_diagnostic=float(nll.sum() / mask.size),
    )
    return result


def grouped_loss(ce_values, audio_weights, text_coefficient=1.0):
    """One authored joint row; no claim about unspecified training masks."""
    ce, weights = np.asarray(ce_values, dtype=np.float64), np.asarray(audio_weights, dtype=np.float64)
    if (ce.ndim != 1 or weights.ndim != 1 or len(ce) != len(weights) + 1
            or len(weights) == 0 or not np.isfinite(ce).all()
            or not np.isfinite(weights).all() or np.any(ce < 0) or np.any(weights <= 0)
            or not math.isfinite(text_coefficient) or text_coefficient < 0):
        raise ValueError("finite nonnegative CE/text coefficient and positive audio weights required")
    numerator = float(np.dot(ce[1:], weights))
    denominator = float(weights.sum())
    text_loss = float(ce[0] * text_coefficient)
    return {"audio_numerator": numerator, "audio_denominator": denominator,
            "text_loss": text_loss, "loss": text_loss + numerator / denominator}


def merge_streams(proposed, observed_user, codebooks, cardinality, live=True):
    """Original toy ownership policy, not the exact Moshi LMGen state machine."""
    _integer(codebooks, 1, 8, "codebooks")
    _integer(cardinality, 2, 256, "cardinality")
    if (type(live) is not bool or not isinstance(proposed, list)
            or len(proposed) != 1 + 2 * codebooks or not isinstance(observed_user, list)
            or len(observed_user) != codebooks):
        raise ValueError("joint proposal and observed user stream dimensions disagree")
    for value in proposed + observed_user:
        _integer(value, 0, cardinality - 1, "toy stream ID")
    boundary = 1 + codebooks
    return {
        "mode": "live_observed_user" if live else "offline_generated_both",
        "row": proposed[:boundary] + observed_user if live else proposed.copy(),
        "generated_indices": list(range(boundary if live else len(proposed))),
        "observed_indices": list(range(boundary, len(proposed))) if live else [],
    }


def nominal_rate(duration_s, frame_rate_hz, codebooks, cardinality):
    """Fixed power-of-two codebook metadata, separate from the small-table cap."""
    for value in (duration_s, frame_rate_hz):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise ValueError("duration and rate must be finite positive numbers")
    if type(codebooks) is not int or codebooks < 1 or type(cardinality) is not int or cardinality < 2:
        raise ValueError("positive codebook count and cardinality>=2 required")
    if cardinality & (cardinality - 1):
        raise ValueError("this nominal-bit example requires a power-of-two cardinality")
    frames = duration_s * frame_rate_hz
    if not math.isfinite(frames) or frames != int(frames):
        raise ValueError("this fixed example requires an integral frame count")
    count = int(frames) * codebooks
    return {"frames": int(frames), "indices": count,
            "bits_per_index": cardinality.bit_length() - 1,
            "nominal_bits": count * (cardinality.bit_length() - 1)}
