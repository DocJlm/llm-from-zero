"""Independent standard-library arithmetic. No torch or mechanisms imports."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import combinations, product
import math
import random


def arrays(spec):
    result = {}
    for name, item in spec.items():
        vals, shape = item["values_row_major"], item["shape"]
        result[name] = vals[:] if len(shape) == 1 else [vals[i * shape[1]:(i + 1) * shape[1]] for i in range(shape[0])]
    return result


def vm(vector, matrix):
    return [sum(vector[k] * matrix[k][j] for k in range(len(vector))) for j in range(len(matrix[0]))]


def softmax(values):
    if not values:
        return []
    peak = max(values)
    terms = [math.exp(v - peak) for v in values]
    total = sum(terms)
    return [v / total for v in terms]


def forward(ids, doc, valid, positions, spec, delta, visibility="bidirectional"):
    w = arrays(spec)
    result = []
    for r, row in enumerate(ids):
        d = len(w["E"][0])
        z = [[w["E"][tok][j] + w["P"][positions[r][i]][j] + delta[r][i][j] if valid[r][i] else 0.0
              for j in range(d)] for i, tok in enumerate(row)]
        qs, ks, vs = ([vm(v, w[n]) for v in z] for n in ("Wq", "Wk", "Wv"))
        out = []
        for i in range(len(row)):
            if not valid[r][i]:
                out.append([0.0] * 5)
                continue
            indices = [j for j in range(len(row)) if valid[r][j] and doc[r][j] == doc[r][i]
                       and (visibility != "causal_control" or j <= i)]
            scores = [sum(a * b for a, b in zip(qs[i], ks[j])) / math.sqrt(len(qs[i])) for j in indices]
            weights = softmax(scores)
            mixed = [sum(weights[k] * vs[j][c] for k, j in enumerate(indices)) for c in range(len(vs[i]))]
            projected = vm(mixed, w["Wo"])
            hidden = [math.tanh(z[i][c] + projected[c]) for c in range(d)]
            out.append([v + b for v, b in zip(vm(hidden, w["Wlm"]), w["b"])])
        result.append(out)
    return result


def aligned(raw, doc, valid, mode):
    result, sources = [], []
    for r, row in enumerate(raw):
        values, source = [], []
        for i in range(len(row)):
            j = i if mode == "same_position" else i - 1
            if valid[r][i] and j >= 0 and valid[r][j] and doc[r][j] == doc[r][i]:
                values.append(row[j][:])
                source.append(j)
            else:
                values.append([0.0] * 5)
                source.append(-1)
        result.append(values)
        sources.append(source)
    return result, sources


def scalar_cart(ids, doc, valid, positions, selected, p):
    result = []
    for r, row in enumerate(ids):
        weights = []
        for i in range(len(row)):
            total = 0.0
            if selected[r][i] and valid[r][i]:
                for j, token in enumerate(row):
                    distance = abs(positions[r][i] - positions[r][j])
                    if valid[r][j] and doc[r][j] == doc[r][i] and token != 5 and distance:
                        total += .5 * p * (1 - p) ** (distance - 1)
            weights.append(total)
        result.append(weights)
    return result


def evaluate(fixture, spec=None, delta=None, mode="same_position", reduction="fixed_token", selected=None):
    cfg = fixture["training"]
    spec = fixture["parameters"] if spec is None else spec
    delta = cfg["delta"] if delta is None else delta
    mask = cfg["selected_mask"] if selected is None else selected
    noisy = [[5 if mask[r][i] else tok for i, tok in enumerate(row)] for r, row in enumerate(cfg["clean_ids"])]
    raw = forward(noisy, cfg["doc_ids"], cfg["valid"], cfg["position_ids"], spec, delta)
    logits, sources = aligned(raw, cfg["doc_ids"], cfg["valid"], mode)
    cart = scalar_cart(noisy, cfg["doc_ids"], cfg["valid"], cfg["position_ids"], mask, .1)
    counts, sums = {}, {}
    ce = [[0.0] * len(row) for row in noisy]
    number_masks = 0
    for r, row in enumerate(noisy):
        for i in range(len(row)):
            if not cfg["target_eligible"][r][i]:
                continue
            key = (r, cfg["doc_ids"][r][i])
            counts[key] = counts.get(key, 0) + 1
            sums.setdefault(key, 0.0)
            if mask[r][i]:
                values = logits[r][i]
                peak = max(values)
                value = peak + math.log(sum(math.exp(v - peak) for v in values)) - values[cfg["clean_ids"][r][i]]
                ce[r][i] = value
                factor = cart[r][i] if reduction == "cart" else 1 / cfg["doc_t"][str(key[1])]
                sums[key] += value * factor
                number_masks += 1
    numerator = sum(sums.values())
    if reduction == "response_mean":
        value = sum(sums[k] / counts[k] for k in counts) / len(counts)
    elif reduction == "random_mask":
        value = numerator / number_masks if number_masks else 0.0
    else:
        value = numerator / sum(counts.values())
    return {"loss": value, "raw_logits": raw, "aligned_logits": logits, "sources": sources,
            "ce": ce, "numerator": numerator, "cart_weights": cart,
            "targets": sum(counts.values()), "masks": number_masks, "responses": len(counts)}


def finite_differences(fixture, mode, reduction, h=1e-5):
    spec, delta = deepcopy(fixture["parameters"]), deepcopy(fixture["training"]["delta"])
    output = {name: [] for name in spec}
    for name in spec:
        values = spec[name]["values_row_major"]
        for i, original in enumerate(values):
            values[i] = original + h
            plus = evaluate(fixture, spec, delta, mode, reduction)["loss"]
            values[i] = original - h
            minus = evaluate(fixture, spec, delta, mode, reduction)["loss"]
            values[i] = original
            output[name].append((plus - minus) / (2 * h))
    inputs = []
    for row in delta:
        for token in row:
            for i, original in enumerate(token):
                token[i] = original + h
                plus = evaluate(fixture, spec, delta, mode, reduction)["loss"]
                token[i] = original - h
                minus = evaluate(fixture, spec, delta, mode, reduction)["loss"]
                token[i] = original
                inputs.append((plus - minus) / (2 * h))
    output["delta"] = inputs
    return output


def tv(first, second):
    return sum(abs(first.get(k, F(0)) - second.get(k, F(0))) for k in set(first) | set(second)) / 2


def marginal(joint, canvas, position):
    compatible = {key: value for key, value in joint.items() if all(c == "M" or key[i] == c for i, c in enumerate(canvas))}
    norm = sum(compatible.values())
    if not norm:
        raise ValueError("conditioning event has zero probability")
    return {token: sum(p for key, p in compatible.items() if key[position] == token) / norm for token in ("A", "B")}


def independent_reverse(joint, steps):
    dist = {"MM": F(1)}
    for step in range(steps):
        ratio = F(steps - step - 1, steps - step)
        nxt = {}
        for canvas, mass in dist.items():
            options = []
            for i, char in enumerate(canvas):
                if char != "M":
                    options.append({char: F(1)})
                else:
                    mar = marginal(joint, canvas, i)
                    options.append({"M": ratio, "A": (1 - ratio) * mar["A"], "B": (1 - ratio) * mar["B"]})
            for pair in product(*[list(o) for o in options]):
                value = mass * options[0][pair[0]] * options[1][pair[1]]
                if value:
                    key = "".join(pair)
                    nxt[key] = nxt.get(key, F(0)) + value
        dist = nxt
    return dist


def sequential_policy(joint, confidence):
    dist = {}
    probs = [marginal(joint, "MM", i) for i in range(2)]
    for pair in product("AB", repeat=2):
        candidate_mass = probs[0][pair[0]] * probs[1][pair[1]]
        positions = {max(range(2), key=lambda i: (probs[i][pair[i]], -i)): F(1)} if confidence else {0: F(1, 2), 1: F(1, 2)}
        for chosen, p_chosen in positions.items():
            canvas = ["M", "M"]
            canvas[chosen] = pair[chosen]
            other = 1 - chosen
            second = marginal(joint, canvas, other)
            for token, p in second.items():
                completed = canvas[:]
                completed[other] = token
                key = "".join(completed)
                dist[key] = dist.get(key, F(0)) + candidate_mass * p_chosen * p
    return dist


def fraction_dict(mapping):
    return {k: str(v) for k, v in sorted(mapping.items())}


def exact_oracles():
    dependent = {"AA": F(1, 2), "BB": F(1, 2)}
    independent = {key: F(1, 4) for key in ("AA", "AB", "BA", "BB")}
    biased = {"AA": F(3, 5), "AB": F(1, 10), "BA": F(1, 10), "BB": F(1, 5)}
    target_half = {"MM": F(1, 4), "AM": F(1, 8), "BM": F(1, 8), "MA": F(1, 8), "MB": F(1, 8), "AA": F(1, 8), "BB": F(1, 8)}
    half_ind = {"".join(pair): {"M": F(1, 2), "A": F(1, 4), "B": F(1, 4)}[pair[0]] * {"M": F(1, 2), "A": F(1, 4), "B": F(1, 4)}[pair[1]] for pair in product("MAB", repeat=2)}
    sampled = sequential_policy(biased, True)
    # Fixed-t enumerations, with CE deliberately independent of the mask.
    fixed, random_mean, nonempty = F(0), F(0), F(0)
    for bits in product((0, 1), repeat=2):
        m = sum(bits)
        probability = F(1, 4) ** m * F(3, 4) ** (2 - m)
        weighted = 4 * sum((F(7, 10), F(13, 10))[i] * bits[i] for i in range(2))
        fixed += probability * weighted / 2
        if m:
            random_mean += probability * weighted / m
            nonempty += probability
    count_tables = []
    for n in range(1, 6):
        a, b = F(0), F(0)
        for m in range(1, n + 1):
            integrated = F(math.factorial(m - 1) * math.factorial(n - m), math.factorial(n))
            count_coeff = F(1, m * math.comb(n, m))
            assert integrated == count_coeff
            for subset in combinations(range(n), m):
                ce_sum = sum(F(2, 5) + F(13, 100) * (i + 1) + F(7, 100) * m + F(1, 50) * sum(j + 1 for j in subset) for i in subset)
                a += integrated * ce_sum / n
                b += count_coeff * ce_sum / n
        count_tables.append({"n": n, "integrated_normalized": str(a), "fixed_count_normalized": str(b)})
    return {"fixed_t": {"fixed_token": str(fixed), "random_mask_empty_zero": str(random_mean), "random_mask_conditioned_nonempty": str(random_mean / nonempty)},
            "fixed_count_tables": count_tables,
            "dependent": {str(s): {"distribution": fraction_dict(independent_reverse(dependent, s)), "tv": str(tv(dependent, independent_reverse(dependent, s)))} for s in (1, 2, 4)},
            "sequential_dependent": fraction_dict(sequential_policy(dependent, False)),
            "independent_one_step": fraction_dict(independent_reverse(independent, 1)),
            "half_time": {"true": fraction_dict(target_half), "independent": fraction_dict(half_ind), "tv": str(tv(target_half, half_ind))},
            "confidence": {"target": fraction_dict(biased), "random_position": fraction_dict(sequential_policy(biased, False)), "candidate_confidence": fraction_dict(sampled), "tv": str(tv(biased, sampled))}}


def replay_decode(fixture, mode, policy, schedule, greedy):
    c = fixture["decoding"]
    x = deepcopy(c["initial_ids"])
    b, t, steps = len(x), len(x[0]), c["steps"]
    initial = [sum(row) for row in c["mutable"]]
    plans = []
    for n in initial:
        if schedule == "quotient_remainder":
            plans.append([n // steps + (j < n % steps) for j in range(steps)])
        else:
            plan, left = [], n
            for j in range(steps):
                now, nxt = 1 - (1 - c["dream_eps"]) * j / steps, 1 - (1 - c["dream_eps"]) * (j + 1) / steps
                take = left if j == steps - 1 else math.floor(left * (1 - nxt / now))
                plan.append(take)
                left -= take
            plans.append(plan)
    trace, total = [], 0
    for step in range(steps if sum(initial) else 0):
        zero = [[[0.0] * fixture["shape"]["d"] for _ in row] for row in x]
        raw = forward(x, c["doc_ids"], c["valid"], c["position_ids"], fixture["parameters"], zero)
        values, _ = aligned(raw, c["doc_ids"], c["valid"], mode)
        probs = [[softmax([v / c["temperature"] for v in token]) for token in row] for row in values]
        before, candidates, confs, selected, remaining, budgets = deepcopy(x), [], [], [], [], []
        for r, row in enumerate(x):
            mask = [i for i, token in enumerate(row) if c["mutable"][r][i] and token == 5]
            remaining.append(mask)
            total += len(mask)
            candidate, confidence = [-1] * t, [None] * t
            for i in mask:
                p = probs[r][i]
                if greedy:
                    token = p.index(max(p))
                else:
                    u, acc, token = c["uniform_tapes"]["candidate_tokens"][step][r][i], 0, 4
                    for k, v in enumerate(p):
                        acc += v
                        if u < acc:
                            token = k
                            break
                candidate[i], confidence[i] = token, p[token]
            if schedule == "bernoulli":
                ratio = (1 - (1 - c["dream_eps"]) * (step + 1) / steps) / (1 - (1 - c["dream_eps"]) * step / steps)
                chosen = [i for i in mask if step == steps - 1 or c["uniform_tapes"]["bernoulli_reveal"][step][r][i] < 1 - ratio]
                count = len(chosen)
            else:
                count = plans[r][step]
                ordered = sorted(mask, key=(lambda i: (-confidence[i], i)) if policy == "confidence" else (lambda i: (c["uniform_tapes"]["position_priority"][step][r][i], i)))
                chosen = ordered[:count]
            for i in chosen:
                row[i] = candidate[i]
            candidates.append(candidate)
            confs.append(confidence)
            selected.append(chosen)
            budgets.append(count)
        trace.append({"before": before, "probabilities": probs, "candidates": candidates, "confidence": confs,
                      "remaining": remaining, "budgets": budgets, "selected": selected, "after": deepcopy(x)})
    display = []
    for r, row in enumerate(x):
        answer = [v for i, v in enumerate(row) if c["mutable"][r][i]]
        display.append(answer[:answer.index(4)] if 4 in answer else answer)
    return {"alignment": mode, "policy": policy, "schedule": schedule, "greedy": greedy, "steps": trace,
            "final_ids": x, "display_ids": display, "calls": len(trace), "physical_positions": b * t * len(trace),
            "valid_positions": sum(map(sum, c["valid"])) * len(trace), "candidate_positions": total}


def count_network_expectation(fixture):
    f = deepcopy(fixture)
    cfg = f["training"]
    targets = [i for i, value in enumerate(cfg["target_eligible"][1]) if value]
    # Each of the other documents has valid targets but contributes no masked terms.
    records, exact, count = [], 0.0, 0.0
    n = len(targets)
    for m in range(1, n + 1):
        for subset in combinations(targets, m):
            mask = [[False] * len(row) for row in cfg["clean_ids"]]
            for i in subset:
                mask[1][i] = True
            ce = evaluate(f, selected=mask)["ce"][1]
            total = sum(ce[i] for i in subset)
            integrated = math.factorial(m - 1) * math.factorial(n - m) / math.factorial(n)
            weight = 1 / (m * math.comb(n, m))
            exact += integrated * total / n
            count += weight * total / n
            records.append({"subset": list(subset), "ce_sum": total, "normalized_estimate": total / m})
    by_subset = {tuple(r["subset"]): r["normalized_estimate"] for r in records}
    rng = random.Random(fixture["decoding"]["seeds"]["fixed_count_mc"])
    draws = []
    for _ in range(fixture["oracle"]["fixed_count_mc_samples"]):
        m = rng.randrange(1, n + 1)
        draws.append(tuple(sorted(rng.sample(targets, m))))
    mc = sum(by_subset[s] for s in draws) / len(draws)
    return {"records": records, "integrated_normalized": exact, "fixed_count_normalized": count,
            "mc_draws": [list(s) for s in draws], "mc_samples": len(draws), "mc_value": mc, "mc_error": mc - exact}


def jacobian_finite_difference(fixture, mode, visibility, h=1e-5):
    c = fixture["training"]
    noisy = [[5 if c["selected_mask"][r][i] else token for i, token in enumerate(row)] for r, row in enumerate(c["clean_ids"])]
    delta = deepcopy(c["delta"])
    targets = [(r, i) for r, row in enumerate(noisy) for i in range(len(row)) if c["target_eligible"][r][i]]
    b, t, d = len(delta), len(delta[0]), len(delta[0][0])
    result = [[[[[0.0] * d for _ in range(t)] for _ in range(b)] for _ in range(5)] for _ in targets]
    def values():
        raw = forward(noisy, c["doc_ids"], c["valid"], c["position_ids"], fixture["parameters"], delta, visibility)
        return aligned(raw, c["doc_ids"], c["valid"], mode)[0]
    for r in range(b):
        for i in range(t):
            for k in range(d):
                original = delta[r][i][k]
                delta[r][i][k] = original + h
                plus = values()
                delta[r][i][k] = original - h
                minus = values()
                delta[r][i][k] = original
                for n, (tr, ti) in enumerate(targets):
                    for v in range(5):
                        result[n][v][r][i][k] = (plus[tr][ti][v] - minus[tr][ti][v]) / (2 * h)
    return result
