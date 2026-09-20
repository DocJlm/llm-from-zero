"""Independent list/math oracle. This file deliberately imports no tensor implementation."""
import math


def dot(a, b):
    return math.fsum(x * y for x, y in zip(a, b, strict=True))


def mv(matrix, vector):
    return [dot(row, vector) for row in matrix]


def softmax(values):
    maximum = max(values)
    exponentials = [math.exp(v - maximum) for v in values]
    total = math.fsum(exponentials)
    return [v / total for v in exponentials]


def rotate(vector, position):
    result = []
    for j in range(0, len(vector), 2):
        angle = position * 10000 ** (-j / len(vector))
        a, b = vector[j:j + 2]
        result.extend([a * math.cos(angle) - b * math.sin(angle),
                       a * math.sin(angle) + b * math.cos(angle)])
    return result


def rms(vector, gain, epsilon):
    scale = math.sqrt(dot(vector, vector) / len(vector) + epsilon)
    return [v / scale * g for v, g in zip(vector, gain, strict=True)]


def mla(inputs, weights, dimensions):
    """Explicit expanded keys/values, with separate rotary dot products."""
    h, dk, dr, dv = (dimensions[k] for k in ('heads', 'content', 'rotary', 'value'))
    outputs, all_probabilities = [], []
    for sequence in inputs:
        length = len(sequence)
        latent = [rms(mv(weights['down'], x), weights['gain'], dimensions['epsilon'])
                  for x in sequence]
        keys = [[mv(weights['key_up'][i], c) for c in latent] for i in range(h)]
        values = [[mv(weights['value_up'][i], c) for c in latent] for i in range(h)]
        rotary_keys = [rotate(mv(weights['key_rotary'], x), t) for t, x in enumerate(sequence)]
        sequence_outputs = []
        probabilities = [[None] * length for _ in range(h)]
        for t, x in enumerate(sequence):
            qc = mv(weights['query_content'], x)
            qr = mv(weights['query_rotary'], x)
            head_values = []
            for head in range(h):
                query = qc[head * dk:(head + 1) * dk]
                rotary_query = rotate(qr[head * dr:(head + 1) * dr], t)
                logits = [(dot(query, keys[head][j]) + dot(rotary_query, rotary_keys[j]))
                          / math.sqrt(dk + dr) for j in range(t + 1)]
                p = softmax(logits)
                probabilities[head][t] = p + [0.] * (length - t - 1)
                head_values.extend([math.fsum(p[j] * values[head][j][k] for j in range(t + 1))
                                    for k in range(dv)])
            sequence_outputs.append(mv(weights['output'], head_values))
        outputs.append(sequence_outputs)
        all_probabilities.append(probabilities)
    return outputs, all_probabilities


def phases(documents):
    result = []
    for t, doc in enumerate(documents):
        result.append(0 if t == 0 or doc != documents[t - 1] else result[-1] + 1)
    return result


def hybrid(inputs, weights, pattern, window, documents, leak_global=False):
    """Scalar full forward; independent predicate, residual and layer composition."""
    current = inputs
    phase = phases(documents)
    for kind, layer_weights in zip(pattern, weights, strict=True):
        following = []
        for sequence in current:
            q = [rotate(mv(layer_weights['query'], x), phase[t]) for t, x in enumerate(sequence)]
            k = [rotate(mv(layer_weights['key'], x), phase[t]) for t, x in enumerate(sequence)]
            v = [mv(layer_weights['value'], x) for x in sequence]
            sequence_outputs = []
            for t, x in enumerate(sequence):
                visible = [j for j in range(t + 1)
                           if (kind == 'G' or j >= t - window + 1)
                           and (documents[j] == documents[t] or (leak_global and kind == 'G'))]
                p = softmax([dot(q[t], k[j]) / math.sqrt(len(q[t])) for j in visible])
                mixed = [math.fsum(prob * v[j][channel] for prob, j in zip(p, visible, strict=True))
                         for channel in range(len(v[0]))]
                delta = mv(layer_weights['output'], mixed)
                sequence_outputs.append([a + b for a, b in zip(x, delta, strict=True)])
            following.append(sequence_outputs)
        current = following
    return current


def ancestors(pattern, length, window, documents, leak_global=False):
    """Boolean matrix multiplication of layer edges, implemented as nested loops."""
    previous = [[i == j for j in range(length)] for i in range(length)]
    layers = []
    for kind in pattern:
        current = [[False] * length for _ in range(length)]
        for target in range(length):
            for middle in range(target + 1):
                if kind == 'L' and target - middle >= window:
                    continue
                if documents[target] != documents[middle] and not (leak_global and kind == 'G'):
                    continue
                for source in range(length):
                    current[target][source] |= previous[middle][source]
        previous = current
        layers.append([[j for j, active in enumerate(row) if active] for row in current])
    return layers


def squared_objective(outputs):
    return math.fsum(v * v for batch in outputs for row in batch for v in row)


def nested_error(a, b):
    if isinstance(a, list):
        if not isinstance(b, list) or len(a) != len(b):
            raise AssertionError('oracle shape mismatch')
        return max((nested_error(x, y) for x, y in zip(a, b, strict=True)), default=0.)
    return abs(a - b)


def difference(function, container, indices, step=1e-6):
    """Mutate one scalar temporarily; restore even if the function raises."""
    target = container
    for index in indices[:-1]:
        target = target[index]
    index = indices[-1]
    original = target[index]
    try:
        target[index] = original + step
        plus = function()
        target[index] = original - step
        minus = function()
    finally:
        target[index] = original
    return (plus - minus) / (2 * step)
