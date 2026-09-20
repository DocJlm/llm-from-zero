"""Independent stdlib-only, per-document / per-expert forward and finite differences."""
import copy
import math


def dot(x, y):
    return math.fsum(a * b for a, b in zip(x, y))


def mv(x, w):
    return [dot(x, column) for column in zip(*w)]


def add(x, y):
    return [a + b for a, b in zip(x, y)]


def softmax(row):
    maximum = max(row)
    values = [math.exp(v - maximum) for v in row]
    total = math.fsum(values)
    return [v / total for v in values]


def moe_forward(p, k=1, normalize=False, capacity=None, valid=None):
    if valid is None:
        valid = [True] * len(p["x"])
    load = [0] * len(p["w1"])
    output = []
    for row, active in zip(p["x"], valid):
        result = list(row)
        if active:
            probabilities = softmax(mv(row, p["router"]))
            chosen = sorted(range(len(probabilities)), key=lambda e: (-probabilities[e], e))[:k]
            denominator = math.fsum(probabilities[e] for e in chosen) if normalize else 1.0
            for expert in chosen:
                slot = load[expert]
                load[expert] += 1
                if capacity is None or slot < capacity:
                    hidden = [max(0.0, x) for x in mv(row, p["w1"][expert])]
                    value = mv(hidden, p["w2"][expert])
                    gate = probabilities[expert] / denominator
                    result = add(result, [gate * x for x in value])
        output.append(result)
    return output


def moe_loss(p, **kwargs):
    output = moe_forward(p, **kwargs)
    valid = kwargs.get("valid", [True] * len(output))
    values = [x * x for row, active in zip(output, valid) if active for x in row]
    return math.fsum(values) / len(values)


def moe_region_signature(p, k):
    selections = []
    signs = []
    for row in p["x"]:
        score = mv(row, p["router"])
        selections.append(tuple(sorted(range(len(score)), key=lambda e: (-score[e], e))[:k]))
        for w in p["w1"]:
            values = mv(row, w)
            if any(value == 0 for value in values):
                raise ValueError("Finite difference point is on a ReLU boundary")
            signs.append(tuple(value > 0 for value in values))
    return selections, signs


def rms(x, gain, epsilon):
    denominator = math.sqrt(dot(x, x) / len(x) + epsilon)
    return [value / denominator * scale for value, scale in zip(x, gain)]


def gelu(x):
    return 0.5 * x * (1 + math.erf(x / math.sqrt(2)))


def block(p, prefix, x, config):
    """One unpadded document, causal scalar loop; never calls the packed implementation."""
    if not x:
        return []
    c = config["mtp"]
    d = c["dimension"]
    heads = c["attention_heads"]
    dh = d // heads
    norm = [rms(row, p[prefix + ".gain1"], c["epsilon"]) for row in x]
    q, k, v = [[mv(row, p[prefix + "." + name]) for row in norm] for name in ("q", "k", "v")]
    result = []
    for position in range(len(x)):
        combined = []
        for head in range(heads):
            first, last = head * dh, (head + 1) * dh
            scores = [dot(q[position][first:last], k[j][first:last]) / math.sqrt(dh) for j in range(position + 1)]
            weights = softmax(scores)
            combined.extend(math.fsum(weights[j] * v[j][channel] for j in range(position + 1)) for channel in range(first, last))
        residual = add(x[position], mv(combined, p[prefix + ".o"]))
        norm2 = rms(residual, p[prefix + ".gain2"], c["epsilon"])
        hidden = [gelu(z) for z in mv(norm2, p[prefix + ".w1"])]
        result.append(add(residual, mv(hidden, p[prefix + ".w2"])))
    return result


def document_intervals(documents):
    for batch, row in enumerate(documents):
        start = 0
        while start < len(row):
            if row[start] < 0:
                start += 1
                continue
            stop = start + 1
            while stop < len(row) and row[stop] == row[start]:
                stop += 1
            yield batch, start, stop
            start = stop


def label_table(tokens, documents, count):
    result = [[[-100] * count for _ in row] for row in tokens]
    counts = [0] * count
    for batch, start, end in document_intervals(documents):
        for position in range(start, end):
            for offset in range(1, count + 1):
                if position + offset < end:
                    result[batch][position][offset - 1] = tokens[batch][position + offset]
                    counts[offset - 1] += 1
    return result, counts


def mtp_forward(p, tokens, documents, config, mode):
    c = config["mtp"]
    count, vocab, d = c["prediction_heads"], len(c["vocabulary"]), c["dimension"]
    output = [[[[0.0] * vocab for _ in range(count)] for _ in row] for row in tokens]
    for batch, start, stop in document_intervals(documents):
        token_embeddings = [p["embedding"][token] for token in tokens[batch][start:stop]]
        x = [add(row, [(position + 1) * (channel + 1) * c["position_scale"] for channel in range(d)])
             for position, row in enumerate(token_embeddings)]
        h = block(p, "trunk", x, config)
        if mode == "parallel":
            states = [block(p, f"head{k}", h, config) for k in range(count)]
        else:
            states = [h]
            for depth in range(1, count):
                prefix = f"depth{depth}"
                length = max(0, stop - start - depth)
                joined = [rms(h[t], p[prefix + ".gain_previous"], c["epsilon"]) +
                          rms(token_embeddings[t + depth], p[prefix + ".gain_token"], c["epsilon"])
                          for t in range(length)]
                h = block(p, prefix + ".block", [mv(row, p[prefix + ".projection"]) for row in joined], config)
                states.append(h)
        for head, state in enumerate(states):
            for local, row in enumerate(state):
                output[batch][start + local][head] = mv(row, p["unembedding"])
    return output


def mtp_components(logits, tokens, documents, count):
    labels, counts = label_table(tokens, documents, count)
    sums = [0.0] * count
    terms = [[] for _ in range(count)]
    for b, row in enumerate(labels):
        for t, targets in enumerate(row):
            for k, target in enumerate(targets):
                if target >= 0:
                    z = logits[b][t][k]
                    maximum = max(z)
                    terms[k].append(maximum + math.log(math.fsum(math.exp(v - maximum) for v in z)) - z[target])
    sums = [math.fsum(row) for row in terms]
    return sums, counts


def mtp_loss(p, tokens, documents, config, mode, auxiliary_weight=None):
    z = mtp_forward(p, tokens, documents, config, mode)
    sums, counts = mtp_components(z, tokens, documents, config["mtp"]["prediction_heads"])
    weight = config["mtp"]["lambda"] if auxiliary_weight is None else auxiliary_weight
    return sums[0] / counts[0] + weight / (len(sums) - 1) * math.fsum(s / n for s, n in zip(sums[1:], counts[1:]) if n)


def leaves(value, prefix=()):
    if isinstance(value, list):
        for index, part in enumerate(value):
            yield from leaves(part, prefix + (index,))
    else:
        yield prefix, value


def access(value, indices):
    for index in indices:
        value = value[index]
    return value


def assign(value, indices, replacement):
    for index in indices[:-1]:
        value = value[index]
    value[indices[-1]] = replacement


def finite_difference(parameters, key, indices, evaluate, step):
    plus, minus = copy.deepcopy(parameters), copy.deepcopy(parameters)
    original = access(parameters[key], indices)
    assign(plus[key], indices, original + step)
    assign(minus[key], indices, original - step)
    return (evaluate(plus) - evaluate(minus)) / (2 * step)


def max_error(left, right):
    if isinstance(left, list):
        if len(left) != len(right):
            raise ValueError("Shape mismatch in oracle comparison")
        return max((max_error(a, b) for a, b in zip(left, right)), default=0.0)
    return abs(left - right)
