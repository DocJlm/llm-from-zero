"""Original CPU masked-prediction mechanisms, not an upstream model port."""
import math
import torch

DTYPE = torch.float64
PARAM_NAMES = ("E", "P", "Wq", "Wk", "Wv", "Wo", "Wlm", "b")
LOSS_NAMES = ("fixed_token", "response_mean", "random_mask", "cart")


def parameters(fixture, grad=True):
    return {name: torch.tensor(fixture["parameters"][name]["values_row_major"], dtype=DTYPE)
            .reshape(fixture["parameters"][name]["shape"]).requires_grad_(grad) for name in PARAM_NAMES}


def layout(ids, doc, valid, position):
    if not all(isinstance(a, list) for a in (ids, doc, valid, position)):
        raise ValueError("layout must contain lists")
    b = len(ids)
    if not b or any(len(a) != b for a in (doc, valid, position)):
        raise ValueError("nonempty consistent batch required")
    t = len(ids[0])
    docs = []
    for row in range(b):
        if any(len(a[row]) != t for a in (ids, doc, valid, position)):
            raise ValueError("layout shape mismatch")
        ended, prior, expected, seen = False, None, 0, set()
        for i in range(t):
            token, group, use, pos = ids[row][i], doc[row][i], valid[row][i], position[row][i]
            if type(token) is not int or not 0 <= token < 8 or type(group) is not int or type(pos) is not int or type(use) is not bool:
                raise ValueError("invalid layout type/id")
            if not use:
                if token != 7 or group != -1 or pos != 0:
                    raise ValueError("PAD fields must be PAD/-1/0")
                ended = True
                continue
            if ended or group < 0:
                raise ValueError("valid tokens must be a prefix")
            if group != prior:
                if group in seen or token != 6:
                    raise ValueError("each distinct document begins with BOS")
                seen.add(group)
                docs.append((row, group))
                expected, prior = 0, group
            if pos != expected or not 0 <= pos < 8 or (pos > 0 and token in (6, 7)):
                raise ValueError("invalid document position/token")
            expected += 1
    return b, t, docs


def bool_grid(mask, b, t):
    if not isinstance(mask, list) or len(mask) != b or any(not isinstance(row, list) or len(row) != t or any(type(v) is not bool for v in row) for row in mask):
        raise ValueError("mask must be a bool grid with the exact shape")


def corrupt(clean, eligible, selected):
    if not clean or any(len(row) != len(clean[0]) for row in clean):
        raise ValueError("clean shape")
    b, t = len(clean), len(clean[0])
    bool_grid(eligible, b, t)
    bool_grid(selected, b, t)
    out = []
    for r in range(b):
        row = []
        for i in range(t):
            v = clean[r][i]
            if type(v) is not int or not 0 <= v < 8 or v == 5:
                raise ValueError("clean labels cannot contain MASK")
            if eligible[r][i] and v >= 5:
                raise ValueError("target must be an output vocabulary token")
            if selected[r][i] and not eligible[r][i]:
                raise ValueError("selected mask outside target eligibility")
            row.append(5 if selected[r][i] else v)
        out.append(row)
    return out


def predict(ids, doc, valid, position, params, delta, visibility="bidirectional"):
    b, t, _ = layout(ids, doc, valid, position)
    if visibility not in ("bidirectional", "causal_control"):
        raise ValueError("visibility")
    if set(params) != set(PARAM_NAMES):
        raise ValueError("parameter names")
    d = params["E"].shape[1]
    shapes = {"E": (8, d), "P": (8, d), "Wq": (d, params["Wq"].shape[1]),
              "Wk": tuple(params["Wq"].shape), "Wv": (d, params["Wv"].shape[1]),
              "Wo": (params["Wv"].shape[1], d), "Wlm": (d, 5), "b": (5,)}
    if not d or not params["Wq"].shape[1] or not params["Wv"].shape[1] or any(tuple(params[n].shape) != shapes[n] for n in PARAM_NAMES) or tuple(delta.shape) != (b, t, d):
        raise ValueError("parameter/input shape")
    for value in [*params.values(), delta]:
        if value.dtype != DTYPE or value.device.type != "cpu" or not torch.isfinite(value).all():
            raise ValueError("finite CPU float64 required")
    if t == 0:
        return delta.new_zeros((b, 0, 5)) + (sum(p.sum() for p in params.values()) + delta.sum()) * 0
    vi = torch.tensor(valid, dtype=torch.bool)
    di = torch.tensor(doc, dtype=torch.int64)
    z = (params["E"][torch.tensor(ids)] + params["P"][torch.tensor(position)] + delta) * vi[..., None]
    q, k, v = z @ params["Wq"], z @ params["Wk"], z @ params["Wv"]
    allowed = vi[:, :, None] & vi[:, None, :] & (di[:, :, None] == di[:, None, :])
    if visibility == "causal_control":
        allowed = allowed & torch.ones(t, t, dtype=torch.bool).tril()
    # Safe dummy diagonal for PAD queries; their outputs are removed below.
    allowed = allowed | ((~vi)[:, :, None] & torch.eye(t, dtype=torch.bool)[None])
    score = (q @ k.transpose(-1, -2)) / math.sqrt(q.shape[-1])
    attention = torch.softmax(score.masked_fill(~allowed, -torch.inf), dim=-1)
    h = torch.tanh(z + (attention @ v) @ params["Wo"])
    return (h @ params["Wlm"] + params["b"]) * vi[..., None]


def align(raw, doc, valid, mode):
    if mode not in ("same_position", "previous_in_document"):
        raise ValueError("alignment mode")
    b, t, _ = raw.shape
    if len(doc) != b or any(len(row) != t for row in doc) or len(valid) != b or any(len(row) != t for row in valid):
        raise ValueError("alignment shape")
    rows, sources = [], []
    for r in range(b):
        values, indices = [], []
        for i in range(t):
            j = i if mode == "same_position" else i - 1
            legal = valid[r][i] and j >= 0 and valid[r][j] and doc[r][j] == doc[r][i]
            indices.append(j if legal else -1)
            values.append(raw[r, j] if legal else raw[r, i] * 0)
        rows.append(torch.stack(values) if t else raw[r])
        sources.append(indices)
    return torch.stack(rows), sources


def cart_weights(ids, doc, valid, position, selected, p=0.1):
    b, t, _ = layout(ids, doc, valid, position)
    bool_grid(selected, b, t)
    if not isinstance(p, (int, float)) or isinstance(p, bool) or not math.isfinite(p) or not 0 < p <= 1:
        raise ValueError("CART p must be in (0,1]")
    pos = torch.tensor(position)
    dist = (pos[:, :, None] - pos[:, None, :]).abs()
    vi, di = torch.tensor(valid), torch.tensor(doc)
    allowed = vi[:, :, None] & vi[:, None, :] & (di[:, :, None] == di[:, None, :]) & (dist > 0)
    visible = (torch.tensor(ids) != 5) & vi
    if p == 1:
        kernel = (dist == 1).to(DTYPE)
    else:
        kernel = p * torch.pow(torch.tensor(1 - p, dtype=DTYPE), (dist - 1).clamp_min(0))
    return .5 * (kernel * allowed * visible[:, None, :]).sum(-1) * torch.tensor(selected)


def loss(logits, labels, eligible, selected, doc, valid, sources, t_by_doc, reduction, cart=None):
    b, t, vocab = logits.shape
    bool_grid(eligible, b, t)
    bool_grid(selected, b, t)
    if reduction not in LOSS_NAMES or vocab != 5:
        raise ValueError("loss mode/vocabulary")
    if reduction == "cart" and (cart is None or tuple(cart.shape) != (b, t) or not torch.isfinite(cart).all()):
        raise ValueError("finite CART weights with the exact shape required")
    # This connected zero preserves zero gradients even when nothing was masked.
    zero = logits.sum() * 0
    terms, docs, ce_rows = [], {}, [[0.0] * t for _ in range(b)]
    for r in range(b):
        for i in range(t):
            if selected[r][i] and not eligible[r][i]:
                raise ValueError("mask outside target")
            if not eligible[r][i]:
                continue
            if not valid[r][i] or sources[r][i] < 0 or type(labels[r][i]) is not int or not 0 <= labels[r][i] < 5:
                raise ValueError("invalid target/source")
            key = (r, doc[r][i])
            docs.setdefault(key, {"n": 0, "terms": []})["n"] += 1
            value_t = t_by_doc.get(str(doc[r][i]))
            if type(value_t) not in (float, int) or not math.isfinite(value_t) or not 0 < value_t <= 1:
                raise ValueError("loss requires 0 < t <= 1")
            if selected[r][i]:
                ce = torch.logsumexp(logits[r, i], 0) - logits[r, i, labels[r][i]]
                ce_rows[r][i] = float(ce.detach())
                weight = cart[r, i] if reduction == "cart" else 1 / value_t
                term = ce * weight
                docs[key]["terms"].append(term)
                terms.append(term)
    observed_docs = {(r, doc[r][i]) for r in range(b) for i in range(t) if valid[r][i]}
    if not docs or observed_docs != set(docs):
        raise ValueError("every document needs at least one eligible target")
    n, m = sum(d["n"] for d in docs.values()), len(terms)
    numerator = sum(terms, zero)
    if reduction == "response_mean":
        value = sum((sum(d["terms"], zero) / d["n"] for d in docs.values()), zero) / len(docs)
    else:
        denom = m if reduction == "random_mask" else n
        value = numerator / denom if denom else zero
    return value, {"targets": n, "masks": m, "responses": len(docs), "ce": ce_rows,
                   "numerator": float(numerator.detach()), "loss": float(value.detach())}


def transfer_counts(initial, steps, schedule, eps=.001):
    if type(initial) is not int or initial < 0 or type(steps) is not int or steps <= 0:
        raise ValueError("nonnegative count and positive integer steps required")
    if schedule == "quotient_remainder":
        q, r = divmod(initial, steps)
        return [q + int(i < r) for i in range(steps)]
    if schedule != "dream_floor" or not 0 <= eps < 1:
        raise ValueError("schedule/eps")
    remaining, result = initial, []
    for j in range(steps):
        t = 1 - (1 - eps) * j / steps
        s = 1 - (1 - eps) * (j + 1) / steps
        count = remaining if j == steps - 1 else int(remaining * (1 - s / t))
        result.append(count)
        remaining -= count
    return result


def sample_index(prob, u):
    if not 0 <= u < 1:
        raise ValueError("uniform tape outside [0,1)")
    total = 0.0
    for i, p in enumerate(prob):
        total += p
        if u < total:
            return i
    return len(prob) - 1


def decode(fixture, params, alignment="same_position", policy="confidence", schedule="quotient_remainder", greedy=False):
    c = fixture["decoding"]
    x = [row[:] for row in c["initial_ids"]]
    b, t, _ = layout(x, c["doc_ids"], c["valid"], c["position_ids"])
    bool_grid(c["mutable"], b, t)
    if alignment not in ("same_position", "previous_in_document") or type(greedy) is not bool or policy not in ("confidence", "random_priority") or schedule not in ("quotient_remainder", "dream_floor", "bernoulli"):
        raise ValueError("decode policy/schedule")
    steps = c["steps"]
    transfer_counts(0, steps, "quotient_remainder")
    for name in ("candidate_tokens", "position_priority", "bernoulli_reveal"):
        tape = c["uniform_tapes"][name]
        if len(tape) != steps or any(len(item) != b or any(len(row) != t or any(type(v) is not float or not math.isfinite(v) or not 0 <= v < 1 for v in row) for row in item) for item in tape):
            raise ValueError("uniform tape must have shape [steps,batch,time] and values in [0,1)")
    counts = []
    for r in range(b):
        for i in range(t):
            if c["mutable"][r][i] and (not c["valid"][r][i] or x[r][i] != 5):
                raise ValueError("mutable positions must be valid MASKs")
            if not c["mutable"][r][i] and x[r][i] == 5:
                raise ValueError("fixed position cannot be MASK")
        n = sum(c["mutable"][r])
        counts.append(transfer_counts(n, steps, "quotient_remainder" if schedule == "bernoulli" else schedule, c["dream_eps"]))
    if not any(map(any, c["mutable"])):
        return {"alignment": alignment, "policy": policy, "schedule": schedule, "greedy": greedy, "steps": [], "final_ids": x, "display_ids": [[] for _ in range(b)], "calls": 0, "physical_positions": 0, "valid_positions": 0, "candidate_positions": 0}
    temperature = c["temperature"]
    if not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("positive sampling temperature required; use greedy flag")
    trace, total_candidates = [], 0
    for step in range(steps):
        raw = predict(x, c["doc_ids"], c["valid"], c["position_ids"], params,
                      torch.zeros(b, t, params["E"].shape[1], dtype=DTYPE))
        aligned, sources = align(raw, c["doc_ids"], c["valid"], alignment)
        probs = torch.softmax(aligned / temperature, -1).detach().tolist()
        before = [row[:] for row in x]
        candidates, confidence, selections, remaining, budgets = [], [], [], [], []
        for r in range(b):
            indices = [i for i in range(t) if c["mutable"][r][i] and x[r][i] == 5]
            remaining.append(indices)
            total_candidates += len(indices)
            cand, conf = [-1] * t, [None] * t
            for i in indices:
                if sources[r][i] < 0:
                    raise ValueError("generated target lacks aligned source")
                cand[i] = max(range(5), key=lambda k: probs[r][i][k]) if greedy else sample_index(probs[r][i], c["uniform_tapes"]["candidate_tokens"][step][r][i])
                conf[i] = probs[r][i][cand[i]]
            if schedule == "bernoulli":
                now = 1 - (1 - c["dream_eps"]) * step / steps
                nxt = 1 - (1 - c["dream_eps"]) * (step + 1) / steps
                chosen = [i for i in indices if step == steps - 1 or c["uniform_tapes"]["bernoulli_reveal"][step][r][i] < 1 - nxt / now]
                budget = len(chosen)
            else:
                budget = counts[r][step]
                if budget > len(indices):
                    raise ValueError("budget exceeds this row's remaining masks")
                key = (lambda i: (-conf[i], i)) if policy == "confidence" else (lambda i: (c["uniform_tapes"]["position_priority"][step][r][i], i))
                chosen = sorted(indices, key=key)[:budget]
            for i in chosen:
                x[r][i] = cand[i]
            candidates.append(cand)
            confidence.append(conf)
            selections.append(chosen)
            budgets.append(budget)
        trace.append({"before": before, "probabilities": probs, "candidates": candidates, "confidence": confidence,
                      "remaining": remaining, "budgets": budgets, "selected": selections, "after": [row[:] for row in x]})
    display = []
    for r in range(b):
        answer = [x[r][i] for i in range(t) if c["mutable"][r][i]]
        display.append(answer[:answer.index(4)] if 4 in answer else answer)
    return {"alignment": alignment, "policy": policy, "schedule": schedule, "greedy": greedy,
            "steps": trace, "final_ids": x, "display_ids": display, "calls": len(trace),
            "physical_positions": b * t * len(trace), "valid_positions": sum(map(sum, c["valid"])) * len(trace),
            "candidate_positions": total_candidates}
