"""Original bounded CPU arithmetic for Gemma1/2/3 teaching, not a model replica."""
import math
import torch
import torch.nn.functional as F


def finite64(*items):
    for x in items:
        if not isinstance(x, torch.Tensor) or x.dtype != torch.float64 or x.device.type != 'cpu' or x.numel() == 0 or not bool(torch.isfinite(x).all()):
            raise ValueError('Use nonempty finite float64 CPU tensors.')


def rms_norm(x, offset=None, eps=1e-6):
    finite64(x)
    if x.ndim < 1 or not math.isfinite(eps) or eps <= 0:
        raise ValueError('RMSNorm needs a channel axis and positive finite eps.')
    if offset is None:
        offset = torch.zeros(x.shape[-1], dtype=torch.float64)
    finite64(offset)
    if offset.shape != (x.shape[-1],):
        raise ValueError('Learned offset must match the last channel axis.')
    return x / torch.sqrt(x.square().mean(-1, keepdim=True) + eps) * (1 + offset)


def rope(x, positions, base=100., factor=1.):
    """Split-half real/imaginary layout, [heads,time,even_dim], float64 arithmetic."""
    finite64(x, positions)
    if x.ndim != 3 or x.shape[-1] % 2 or positions.shape != (x.shape[1],):
        raise ValueError('RoPE requires [H,T,even D] and [T] positions.')
    if not math.isfinite(base) or base <= 0 or not math.isfinite(factor) or factor <= 0:
        raise ValueError('Base and interpolation factor must be positive and finite.')
    half = x.shape[-1] // 2
    frequencies = base ** (-torch.arange(half, dtype=torch.float64) / half)
    angles = positions[:, None] * frequencies[None, :] / factor
    real, imaginary = x[..., :half], x[..., half:]
    return torch.cat((real * angles.cos() - imaginary * angles.sin(),
                      real * angles.sin() + imaginary * angles.cos()), dim=-1)


def allowed_mask(time, window=None):
    if isinstance(time, bool) or not isinstance(time, int) or time < 1:
        raise ValueError('time must be a positive integer.')
    if window is not None and (isinstance(window, bool) or not isinstance(window, int) or window < 1):
        raise ValueError('window counts visible positions including self, and must be positive.')
    positions = torch.arange(time)
    distance = positions[:, None] - positions[None, :]
    return (distance >= 0) & ((distance < window) if window is not None else True)


def softcap(scores, cap):
    if not math.isfinite(cap) or cap <= 0:
        raise ValueError('cap must be positive and finite.')
    return cap * torch.tanh(scores / cap)


def gqa(q, k, v, *, window=None, cap=2., query_scale=None, qk_norm=False,
        base=100., factor=1.):
    """4Q/2KV is the default example; no physical KV repetition in this path."""
    finite64(q, k, v)
    if q.ndim != 3 or k.ndim != 3 or v.shape != k.shape or q.shape[1:] != k.shape[1:] or q.shape[0] % k.shape[0]:
        raise ValueError('Q[Hq,T,D], K/V[Hkv,T,D], Hq divisible by Hkv are required.')
    heads, time, width = q.shape
    scalar = width if query_scale is None else query_scale
    if not math.isfinite(scalar) or scalar <= 0:
        raise ValueError('query_scale is the positive squared divisor, not necessarily D.')
    if qk_norm:
        q, k = rms_norm(q), rms_norm(k)
    positions = torch.arange(time, dtype=torch.float64)
    q, k = rope(q, positions, base, factor), rope(k, positions, base, factor)
    group = heads // k.shape[0]
    q_grouped = q.reshape(k.shape[0], group, time, width)
    scores = torch.einsum('hgtd,hsd->hgts', q_grouped, k).reshape(heads, time, time) / math.sqrt(scalar)
    capped = scores if cap is None else softcap(scores, cap)
    mask = allowed_mask(time, window)
    probabilities = capped.masked_fill(~mask, -torch.inf).softmax(-1)
    grouped_p = probabilities.reshape(k.shape[0], group, time, time)
    output = torch.einsum('hgts,hsd->hgtd', grouped_p, v).reshape(heads, time, width)
    return output, probabilities, scores


def branch_residual(x, matrix):
    """A tiny linear sublayer with pre-RMS, branch post-RMS and residual addition."""
    finite64(x, matrix)
    if x.ndim != 2 or matrix.shape != (x.shape[-1], x.shape[-1]):
        raise ValueError('Use [T,D] input and [D,D] linear map.')
    branch = rms_norm(x) @ matrix
    return x + rms_norm(branch), branch


def geglu(x, gate_weight, up_weight, down_weight):
    finite64(x, gate_weight, up_weight, down_weight)
    if x.ndim != 2 or gate_weight.ndim != 2 or gate_weight.shape != up_weight.shape or gate_weight.shape[0] != x.shape[-1] or down_weight.shape != (gate_weight.shape[1], x.shape[-1]):
        raise ValueError('GeGLU requires X[T,D], gate/up[D,M], down[M,D].')
    return (F.gelu(x @ gate_weight, approximate='tanh') * (x @ up_weight)) @ down_weight


def distribution(p):
    finite64(p)
    if p.ndim != 1 or bool((p < 0).any()) or abs(float(p.detach().sum()) - 1) > 1e-12:
        raise ValueError('Target must be a nonnegative vector summing to one.')


def distillation(logits, teacher):
    distribution(teacher)
    finite64(logits)
    if logits.shape != teacher.shape:
        raise ValueError('Logits and target must have identical shape.')
    logq = logits.log_softmax(0)
    p = teacher.detach()
    nonzero = p > 0
    entropy = -(p[nonzero] * p[nonzero].log()).sum()
    cross_entropy = -(p * logq).sum()
    return cross_entropy, cross_entropy - entropy, entropy


def restricted_teacher(teacher, selected):
    """Explicit chosen subset, not an implementation of Gemma3's unspecified sampling policy."""
    distribution(teacher)
    if not selected or len(set(selected)) != len(selected) or any(isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < teacher.numel() for i in selected):
        raise ValueError('Choose a nonempty set of distinct valid integer indices.')
    target = torch.zeros_like(teacher)
    target[selected] = teacher.detach()[selected]
    if float(target.sum()) == 0:
        raise ValueError('Chosen subset must have positive probability mass.')
    return target / target.sum()


def spatial_pool(features, block=4):
    """Features [H,W,C] after the vision encoder; no image encoding is performed."""
    finite64(features)
    if features.ndim != 3 or isinstance(block, bool) or not isinstance(block, int) or block < 1:
        raise ValueError('Use [H,W,C] features and positive integer block.')
    height, width, channels = features.shape
    if height % block or width % block:
        raise ValueError('Spatial dimensions must be divisible by pooling block.')
    return features.reshape(height // block, block, width // block, block, channels).mean((1, 3))


def kv_budget(tokens=131072, batch=1, element_bytes=2):
    """Gemma3-4B dimensions with an explicit 128K override, not historical default config."""
    for value in (tokens, batch, element_bytes):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError('Resource counts must be positive integers.')
    layers, kv_heads, head_dim, window = 34, 4, 256, 1024
    global_layers = layers // 6
    local_layers = layers - global_layers
    bytes_per_position_layer = batch * 2 * kv_heads * head_dim * element_bytes
    full = bytes_per_position_layer * layers * tokens
    compact = bytes_per_position_layer * (global_layers * tokens + local_layers * min(tokens, window))
    return {'tokens': tokens, 'batch': batch, 'element_bytes': element_bytes,
            'layers': layers, 'global_layers': global_layers, 'local_layers': local_layers,
            'kv_heads': kv_heads, 'head_dim': head_dim, 'local_window': window,
            'full_allocated_bytes': full, 'compact_theoretical_bytes': compact,
            'full_GiB': full / 2**30, 'compact_GiB': compact / 2**30}
