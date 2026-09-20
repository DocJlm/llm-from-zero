"""Independent standard-library arithmetic; no torch/main implementation imports."""
import copy
import math
from fractions import Fraction

KEYS = ("X", "W1", "b1", "A1", "B1", "W2", "b2", "A2", "B2")

def zeros(value):
    return [zeros(x) for x in value] if isinstance(value, list) else 0.0

def coordinates(value, prefix=()):
    if isinstance(value, list):
        for i, item in enumerate(value):
            yield from coordinates(item, prefix + (i,))
    else:
        yield prefix

def item(value, index):
    for i in index:
        value = value[i]
    return value

def change(value, index, increment):
    for i in index[:-1]:
        value = value[i]
    value[index[-1]] += increment

def layer(inp, W, b, A, B, scale, mask):
    masked = [x * m for x, m in zip(inp, mask, strict=True)]
    u = [math.fsum(a * x for a, x in zip(row, masked, strict=True)) for row in A]
    out = [math.fsum(w * x for w, x in zip(row, inp, strict=True)) + bias
           + scale * math.fsum(bv * av for bv, av in zip(br, u, strict=True))
           for row, bias, br in zip(W, b, B, strict=True)]
    return out, (inp, masked, u, mask)

def layer_backward(dz, state, number, scale, cache, grad):
    inp, masked, u, mask = cache
    W, A, B = (state[f"{k}{number}"] for k in ("W", "A", "B"))
    du = [scale * math.fsum(B[j][a] * dz[j] for j in range(len(dz))) for a in range(len(A))]
    for j, delta in enumerate(dz):
        grad[f"b{number}"][j] += delta
        for k, value in enumerate(inp):
            grad[f"W{number}"][j][k] += delta * value
        for a, value in enumerate(u):
            grad[f"B{number}"][j][a] += scale * delta * value
    for a, delta in enumerate(du):
        for k, value in enumerate(masked):
            grad[f"A{number}"][a][k] += delta * value
    return [math.fsum(W[j][k] * dz[j] for j in range(len(dz)))
            + mask[k] * math.fsum(A[a][k] * du[a] for a in range(len(A))) for k in range(len(inp))]

def network(state, labels, scales, masks=None, backward=False):
    count = sum(label != -100 for label in labels)
    if not count:
        raise ValueError("no valid targets")
    if masks is None:
        masks = [[[1.0] * 4 for _ in labels] for _ in range(2)]
    losses, outputs, preacts = [], [], []
    grad = {key: zeros(state[key]) for key in KEYS}
    for i, (x, target) in enumerate(zip(state["X"], labels, strict=True)):
        z, c1 = layer(x, state["W1"], state["b1"], state["A1"], state["B1"], scales[0], masks[0][i])
        h = [max(0.0, value) for value in z]
        out, c2 = layer(h, state["W2"], state["b2"], state["A2"], state["B2"], scales[1], masks[1][i])
        outputs.append(out); preacts.append(z)
        if target == -100:
            continue
        mx = max(out)
        exp = [math.exp(v - mx) for v in out]
        denom = math.fsum(exp)
        losses.append(mx + math.log(denom) - out[target])
        if backward:
            do = [(v / denom - int(j == target)) / count for j, v in enumerate(exp)]
            dh = layer_backward(do, state, 2, scales[1], c2, grad)
            dz = [g if z[j] > 0 else 0.0 for j, g in enumerate(dh)]
            grad["X"][i] = layer_backward(dz, state, 1, scales[0], c1, grad)
    return {"loss": math.fsum(losses) / count, "logits": outputs, "preactivation": preacts, "gradients": grad}

def difference(state, labels, scales, keys, masks=None, step=1e-6):
    result = {key: zeros(state[key]) for key in keys}
    for key in keys:
        for index in coordinates(state[key]):
            plus, minus = copy.deepcopy(state), copy.deepcopy(state)
            change(plus[key], index, step); change(minus[key], index, -step)
            value = (network(plus, labels, scales, masks)["loss"] - network(minus, labels, scales, masks)["loss"]) / (2 * step)
            change(result[key], index, value)
    return result

def dynamic_codebook():
    values = [Fraction(0), Fraction(1)]
    for i in range(7):
        for j in range(2 ** i):
            mean = Fraction(1, 10) + Fraction(9, 10) * Fraction(2 * j + 1, 2 ** (i + 1))
            value = Fraction(1, 10 ** (6 - i)) * mean
            values.extend((value, -value))
    return [float(v) for v in sorted(values)]

def nearest(value, table):
    return min(range(len(table)), key=lambda i: (abs(value - table[i]), i))

def quantize(values, table, blocksize):
    codes, scales = [], []
    for start in range(0, len(values), blocksize):
        block = values[start:start + blocksize]
        scale = max(map(abs, block))
        scales.append(scale)
        codes.extend(nearest(v / scale if scale else 0.0, table) for v in block)
    return codes, scales

def dequantize(codes, scales, table, blocksize):
    return [table[code] * scales[i // blocksize] for i, code in enumerate(codes)]

def double_quantize(scales, blocksize):
    offset = math.fsum(scales) / len(scales)
    table = dynamic_codebook()
    codes, second = quantize([x - offset for x in scales], table, blocksize)
    restored = [v + offset for v in dequantize(codes, second, table, blocksize)]
    return {"offset": offset, "codes": codes, "second_scales": second, "restored": restored}

def packed(codes):
    padded = codes + ([7] if len(codes) % 2 else [])
    return [(padded[i] << 4) | padded[i + 1] for i in range(0, len(padded), 2)]
