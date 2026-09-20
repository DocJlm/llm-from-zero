"""Independent, intentionally slow expressions used only for tiny CPU checks."""
import math
import torch


def pixels_direct(image, side):
    channels, height, width = image.shape
    rows = []
    for top in range(0, height, side):
        for left in range(0, width, side):
            rows.append(torch.stack([image[c, top+y, left+x]
                for y in range(side) for x in range(side) for c in range(channels)]))
    return torch.stack(rows)


def scalar_norm(row, center, eps):
    mean = sum(row) / len(row) if center else 0
    shifted = [v - mean for v in row]
    denominator = torch.sqrt(sum(v*v for v in shifted) / len(row) + eps)
    return torch.stack([v / denominator for v in shifted])


def linear_rows(row, weight, bias=None):
    return torch.stack([sum(row[i] * weight[j, i] for i in range(len(row))) +
                        (bias[j] if bias is not None else 0)
                        for j in range(len(weight))])


def vision_direct(patches, xy, model):
    output = []
    for row, coords in zip(patches, xy.tolist()):
        row = scalar_norm(row, True, model.ln1.eps) * model.ln1.weight + model.ln1.bias
        row = linear_rows(row, model.patch_linear.weight, model.patch_linear.bias)
        row = scalar_norm(row, True, model.ln2.eps) * model.ln2.weight + model.ln2.bias
        if coords[0] >= 0 and coords[1] >= 0:
            row = row + model.position[coords[0], 0] + model.position[coords[1], 1]
        row = scalar_norm(row, True, model.ln3.eps) * model.ln3.weight + model.ln3.bias
        row = scalar_norm(row, False, 1e-6)
        output.append(linear_rows(row, model.output_linear.weight))
    return torch.stack(output)


def audio_direct(frames, projection):
    flat = frames.reshape(-1, frames.shape[-1])
    rows = []
    for row in flat:
        rows.append(linear_rows(scalar_norm(row, False, 1e-6), projection.T))
    return torch.stack(rows).reshape(*frames.shape[:-1], projection.shape[-1])


def rotation_matrix(width, position, fraction=.25, base=1_000_000.):
    matrix = torch.eye(width, dtype=torch.float64)
    for j in range(round(width * fraction / 2)):
        k = j + width // 2
        angle = float(position) / base ** (2*j/width)
        matrix[j, j] = matrix[k, k] = math.cos(angle)
        matrix[j, k] = -math.sin(angle)
        matrix[k, j] = math.sin(angle)
    return matrix


def tied_direct(raw, scale, positions, fraction=.25):
    values = torch.stack([scalar_norm(row, False, 1e-6) for row in raw])
    keys = torch.stack([rotation_matrix(raw.shape[-1], pos, fraction) @ (row * scale)
                        for row, pos in zip(values, positions)])
    return keys, values


def attention_direct(query, key, value):
    output = []
    for t in range(len(query)):
        logits = torch.stack([sum(query[t, j] * key[s, j] for j in range(query.shape[-1]))
                              for s in range(t+1)])
        numerators = torch.exp(logits - logits.max())
        probabilities = numerators / sum(numerators)
        output.append(torch.stack([sum(probabilities[s] * value[s, j] for s in range(t+1))
                                   for j in range(value.shape[-1])]))
    return torch.stack(output)


def coordinate_image():
    c = torch.arange(3)[:, None, None]
    y = torch.arange(12)[None, :, None]
    x = torch.arange(12)[None, None, :]
    return (1000*c + 20*y + x).to(torch.float64)


def head_fixture():
    values = torch.arange(80, dtype=torch.float64).reshape(5, 16)
    raw = .3 + torch.sin(values * .27)
    scale = torch.linspace(.45, 1.55, 16, dtype=torch.float64)
    positions = torch.tensor([0., 1., 3., 7., 11.], dtype=torch.float64)
    query_raw = torch.cos(values * .19 + .7)
    query = torch.stack([rotation_matrix(16, p) @ scalar_norm(row, False, 1e-6)
                         for row, p in zip(query_raw, positions)])
    return raw, scale, positions, query
