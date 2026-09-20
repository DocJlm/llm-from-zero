"""Small attention algorithms. Importing this module performs no numerical work.

The dense reference retains P. The tiled algorithms retain only a current tile
and row summaries, apart from explicitly returned teaching logs and gradients.
All counters describe this Python example, not GPU instructions or memory.
"""

import math


def legal(data, i, j):
    return (data["key_valid"][j]
            and data["q_documents"][i] == data["k_documents"][j]
            and data["k_positions"][j] <= data["q_positions"][i])


def finite(value, label):
    if not math.isfinite(value):
        raise ValueError(f"non-finite {label}: {value!r}")
    return value


def score(data, i, j, scale, shift, stats):
    stats["score_evaluations"] += 1
    return finite(scale * sum(a * b for a, b in zip(data["q"][i], data["k"][j]))
                  + shift, "score")


def exponential(value, stats):
    stats["exponential_calls_attempted"] += 1
    return finite(math.exp(value), "exponential")


def logarithm(value, stats):
    stats["logarithm_calls_attempted"] += 1
    return finite(math.log(value), "logarithm")


def new_stats():
    return {"score_evaluations": 0, "exponential_calls_attempted": 0,
            "logarithm_calls_attempted": 0, "query_blocks": 0,
            "key_block_visits": 0, "max_score_tile_entries": 0}


def dense_forward(data, stats, shift=0.0):
    """Whole-row stable softmax, independently of the summary merge below."""
    nq, nk, dv = len(data["q"]), len(data["k"]), len(data["v"][0])
    scale = 1.0 / math.sqrt(len(data["q"][0]))
    output, lse, valid, keys = [], [], [], []
    probabilities = [[0.0] * nk for _ in range(nq)]
    scores = [[None] * nk for _ in range(nq)]
    for i in range(nq):
        allowed = [j for j in range(nk) if legal(data, i, j)]
        keys.append(allowed)
        valid.append(bool(allowed))
        if not allowed:
            output.append([0.0] * dv)
            lse.append(None)
            continue
        row = [score(data, i, j, scale, shift, stats) for j in allowed]
        maximum = max(row)
        weights = [exponential(s - maximum, stats) for s in row]
        denominator = finite(sum(weights), "dense denominator")
        for j, s, weight in zip(allowed, row, weights):
            scores[i][j] = s
            probabilities[i][j] = weight / denominator
        output.append([finite(sum(probabilities[i][j] * data["v"][j][c]
                                  for j in allowed), "dense output")
                       for c in range(dv)])
        lse.append(finite(maximum + logarithm(denominator, stats), "dense LSE"))
    return {"output": output, "lse": lse, "valid_distribution": valid,
            "legal_keys": keys, "probabilities": probabilities, "scores": scores}


def empty_summary(dv):
    # A missing maximum is an empty-set marker, never used in subtraction.
    return {"valid": False, "m": None, "ell": 0.0, "u": [0.0] * dv}


def summary_copy(summary):
    return {**summary, "u": summary["u"][:]}


def merge_summaries(old, block, stats):
    """Both the denominator and unnormalised numerator use the same factors."""
    if not block["valid"]:
        return summary_copy(old), None, None
    if not old["valid"]:
        return summary_copy(block), None, None
    maximum = max(old["m"], block["m"])
    alpha = exponential(old["m"] - maximum, stats)
    beta = exponential(block["m"] - maximum, stats)
    merged = {"valid": True, "m": maximum,
              "ell": finite(alpha * old["ell"] + beta * block["ell"], "merged ell"),
              "u": [finite(alpha * a + beta * b, "merged u")
                    for a, b in zip(old["u"], block["u"])]}
    return merged, alpha, beta


def tiled_forward(data, stats, key_block, reverse=False, shift=0.0):
    nq, nk, dv = len(data["q"]), len(data["k"]), len(data["v"][0])
    br = data["query_block"]
    scale = 1.0 / math.sqrt(len(data["q"][0]))
    output = [[0.0] * dv for _ in range(nq)]
    lse, valid = [None] * nq, [False] * nq
    # These evidence copies are not part of the bounded algorithm work set.
    events, final_summaries = [], [None] * nq
    starts = list(range(0, nk, key_block))
    if reverse:
        starts.reverse()
    for q_start in range(0, nq, br):
        stats["query_blocks"] += 1
        rows = list(range(q_start, min(q_start + br, nq)))
        summaries = [empty_summary(dv) for _ in rows]
        for k_start in starts:
            stats["key_block_visits"] += 1
            columns = list(range(k_start, min(k_start + key_block, nk)))
            tile = [[score(data, i, j, scale, shift, stats)
                     if legal(data, i, j) else None for j in columns] for i in rows]
            stats["max_score_tile_entries"] = max(
                stats["max_score_tile_entries"], len(rows) * len(columns))
            for local_i, i in enumerate(rows):
                pairs = [(j, s) for j, s in zip(columns, tile[local_i]) if s is not None]
                block = empty_summary(dv)
                if pairs:
                    maximum = max(s for _, s in pairs)
                    weights = [(j, exponential(s - maximum, stats)) for j, s in pairs]
                    block = {"valid": True, "m": maximum,
                             "ell": finite(sum(w for _, w in weights), "block ell"),
                             "u": [finite(sum(w * data["v"][j][c] for j, w in weights),
                                          "block u") for c in range(dv)]}
                before = summary_copy(summaries[local_i])
                merged, alpha, beta = merge_summaries(before, block, stats)
                summaries[local_i] = merged
                events.append({"query": i, "key_start": k_start,
                               "key_indices": columns[:], "legal_keys": [j for j, _ in pairs],
                               "before": before, "block": summary_copy(block),
                               "after": summary_copy(merged), "alpha": alpha, "beta": beta})
            del tile
        for i, summary in zip(rows, summaries):
            final_summaries[i] = summary_copy(summary)
            if summary["valid"]:
                valid[i] = True
                output[i] = [finite(u / summary["ell"], "tiled output") for u in summary["u"]]
                lse[i] = finite(summary["m"] + logarithm(summary["ell"], stats), "tiled LSE")
    return {"output": output, "lse": lse, "valid_distribution": valid,
            "summaries": final_summaries, "events": events,
            "key_block": key_block, "reverse": reverse}


def gradient_zeros(data):
    return {name: [[0.0] * len(row) for row in data[name]] for name in ("q", "k", "v")}


def jacobian_backward(data, dense_cache, stats):
    """Explicit scalar Jacobian: no D=G dot O and no summary/rebuild helper."""
    p, g = dense_cache["probabilities"], data["loss_weights"]
    nq, nk = len(data["q"]), len(data["k"])
    d, dv = len(data["q"][0]), len(data["v"][0])
    scale = 1.0 / math.sqrt(d)
    gradients = gradient_zeros(data)
    dp, ds = [[0.0] * nk for _ in range(nq)], [[0.0] * nk for _ in range(nq)]
    for i in range(nq):
        allowed = dense_cache["legal_keys"][i]
        for j in allowed:
            dp[i][j] = finite(sum(g[i][c] * data["v"][j][c] for c in range(dv)), "dP")
        for j in allowed:
            # P_k (delta_kj - P_j), summed over all legal k, is the full row Jacobian.
            ds[i][j] = finite(sum(dp[i][k] * p[i][k] * ((1.0 if k == j else 0.0) - p[i][j])
                                  for k in allowed), "Jacobian dS")
            for c in range(dv):
                gradients["v"][j][c] += p[i][j] * g[i][c]
            for c in range(d):
                gradients["q"][i][c] += scale * ds[i][j] * data["k"][j][c]
                gradients["k"][j][c] += scale * ds[i][j] * data["q"][i][c]
    return {"gradients": gradients, "dP": dp, "dS": ds}


def rebuild_backward(data, tiled_cache, stats, key_block):
    """Rebuild one probability tile from O/LSE, then discard it."""
    nq, nk = len(data["q"]), len(data["k"])
    d, dv, br = len(data["q"][0]), len(data["v"][0]), data["query_block"]
    scale = 1.0 / math.sqrt(d)
    g = data["loss_weights"]
    gradients = gradient_zeros(data)
    row_d = [finite(sum(a * b for a, b in zip(g[i], tiled_cache["output"][i])), "D")
             for i in range(nq)]
    events = []
    for q_start in range(0, nq, br):
        stats["query_blocks"] += 1
        rows = list(range(q_start, min(q_start + br, nq)))
        for k_start in range(0, nk, key_block):
            stats["key_block_visits"] += 1
            columns = list(range(k_start, min(k_start + key_block, nk)))
            probabilities = [[0.0] * len(columns) for _ in rows]
            count = 0
            for local_i, i in enumerate(rows):
                if not tiled_cache["valid_distribution"][i]:
                    continue  # Empty-row LSE is None, never used in exp/log.
                for local_j, j in enumerate(columns):
                    if legal(data, i, j):
                        s = score(data, i, j, scale, 0.0, stats)
                        probabilities[local_i][local_j] = exponential(s - tiled_cache["lse"][i], stats)
                        count += 1
            stats["max_score_tile_entries"] = max(
                stats["max_score_tile_entries"], len(rows) * len(columns))
            for local_i, i in enumerate(rows):
                for local_j, j in enumerate(columns):
                    if not (tiled_cache["valid_distribution"][i] and legal(data, i, j)):
                        continue
                    p = probabilities[local_i][local_j]
                    dp = sum(g[i][c] * data["v"][j][c] for c in range(dv))
                    ds = finite(p * (dp - row_d[i]), "rebuilt dS")
                    for c in range(dv):
                        gradients["v"][j][c] += p * g[i][c]
                    for c in range(d):
                        gradients["q"][i][c] += scale * ds * data["k"][j][c]
                        gradients["k"][j][c] += scale * ds * data["q"][i][c]
            events.append({"query_start": q_start, "key_start": k_start,
                           "valid_pairs": count, "tile_shape": [len(rows), len(columns)]})
            del probabilities
    return {"gradients": gradients, "D": row_d, "events": events}
