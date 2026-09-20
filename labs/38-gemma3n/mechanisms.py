"""Original small-tensor mechanisms; no model weights or upstream imports.

Float64 is used by the lab to expose algebra. Shapes are deliberately smaller
than Gemma 3n. These functions are not a full Gemma 3n implementation.
"""
from __future__ import annotations

import math
import torch
import torch.nn.functional as F


def rms(x: torch.Tensor, eps: float = 1e-6) -> torch.Tensor:
    if eps <= 0:
        raise ValueError("eps must be positive")
    return x / torch.sqrt(x.square().mean(dim=-1, keepdim=True) + eps)


def gated_ffn(x, gate, up, down, width=None):
    """x[...,D]; gate/up[M,D]; down[D,M]. Slice neurons, not residual D."""
    if gate.ndim != 2 or gate.shape != up.shape:
        raise ValueError("gate and up must have the same [M,D] shape")
    m, d = gate.shape
    if x.shape[-1] != d or down.shape != (d, m):
        raise ValueError("incompatible FFN dimensions")
    width = m if width is None else width
    if not isinstance(width, int) or not 1 <= width <= m:
        raise ValueError("width must select a nonempty prefix")
    g = F.gelu(x @ gate[:width].T, approximate="tanh")
    return (g * (x @ up[:width].T)) @ down[:, :width].T


def ple_prepare(token_ids, table, initial_embeddings, projection, eps=1e-6):
    """table[V,L,P], projection[L,P,D], ids[N], initial[N,D] -> [N,L,P].

    initial_embeddings means input embeddings (possibly supplied multimodal
    embeddings), not the contextual hidden state produced by a decoder layer.
    """
    v, layers, p = table.shape
    if token_ids.ndim != 1 or initial_embeddings.ndim != 2:
        raise ValueError("expected ids[N] and initial_embeddings[N,D]")
    if projection.shape != (layers, p, initial_embeddings.shape[-1]):
        raise ValueError("projection must have [L,P,D] shape")
    if token_ids.shape[0] != initial_embeddings.shape[0]:
        raise ValueError("token/embedding count mismatch")
    if token_ids.dtype != torch.long or bool(((token_ids < 0) | (token_ids >= v)).any()):
        raise ValueError("this text-only toy requires valid integer vocabulary ids")
    lookup = table[token_ids] * math.sqrt(p)
    projected = torch.einsum("nd,lpd->nlp", initial_embeddings, projection)
    projected = rms(projected / math.sqrt(initial_embeddings.shape[-1]), eps)
    return (lookup + projected) / math.sqrt(2)


def ple_inject(corrected, per_layer, gate, output, active_scale, eps=1e-6):
    """corrected[K,N,D], per_layer[N,P]. Active index is fixed at 0.

    Gemma-style PLE delta is added to routes 1..K-1, after AltUp correction.
    Norm gains are fixed to one in this experiment.
    """
    if corrected.ndim != 3 or corrected.shape[0] < 2:
        raise ValueError("need at least two routes [K,N,D]")
    k, n, d = corrected.shape
    if per_layer.ndim != 2 or per_layer.shape[0] != n:
        raise ValueError("per_layer must have shape [N,P]")
    p = per_layer.shape[-1]
    if gate.shape != (p, d) or output.shape != (d, p) or active_scale.shape != (d,):
        raise ValueError("incompatible PLE projection shape")
    context_gate = F.gelu((corrected[0] * active_scale) @ gate.T, approximate="tanh")
    delta = rms((context_gate * per_layer) @ output.T, eps)
    return torch.cat([corrected[:1], corrected[1:] + delta[None]], dim=0), delta


def classic_altup(states, predictor, corrector, expensive, active=0):
    """Algorithm 1 of AltUp: expensive computation consumes OLD active input."""
    if predictor.shape != (len(states), len(states)) or corrector.shape != (len(states),):
        raise ValueError("invalid classic coefficients")
    prediction = predictor @ states
    activated = expensive(states[active])
    innovation = activated - prediction[active]
    return prediction + corrector[:, None] * innovation, prediction, activated


def input_router(x, router, eps=1e-6):
    return torch.tanh((rms(x, eps) / x.shape[-1]) @ router.T)


def gemma_altup(states, router, predictor, corrector, expensive, eps=1e-6):
    """Gemma-style [K,N,D] toy. Active 0; inference path, no weight clipping.

    predictor[K*K,K] maps input-dependent router values to KxK coefficients.
    Expensive function consumes PREDICTED active, unlike the original paper.
    """
    if states.ndim != 3:
        raise ValueError("states must have [K,N,D] shape")
    k, n, d = states.shape
    if router.shape != (k, d) or predictor.shape != (k * k, k) or corrector.shape != (k, k):
        raise ValueError("invalid input-dependent coefficient dimensions")
    features = input_router(states[0], router, eps)
    coefs = (features @ predictor.T).reshape(n, k, k)
    prediction = states + torch.einsum("nij,jnd->ind", coefs, states)
    activated = expensive(prediction[0])
    gains = 1 + input_router(activated, router, eps) @ corrector.T
    innovation = activated - prediction[0]
    corrected = prediction + gains.T[:, :, None] * innovation[None]
    return corrected, prediction, activated, coefs, gains


def low_rank_delta(x, down, up):
    if down.ndim != 2 or up.shape != (x.shape[-1], down.shape[0]) or down.shape[1] != x.shape[-1]:
        raise ValueError("need down[r,D], up[D,r]")
    return (x @ down.T) @ up.T


def laurel_residual(x, down, up, normalized=False, eps=1e-6):
    """Return the augmented residual branch, excluding the main f(x) branch."""
    delta = low_rank_delta(x, down, up)
    return x + (rms(delta, eps) if normalized else delta)


def kv_sources(layer_types, first_shared):
    if not 1 <= first_shared <= len(layer_types):
        raise ValueError("first_shared outside layer range")
    if any(t not in ("local", "global") for t in layer_types):
        raise ValueError("unknown attention type")
    sources = list(range(first_shared))
    for kind in layer_types[first_shared:]:
        matching = [i for i, t in enumerate(layer_types[:first_shared]) if t == kind]
        if not matching:
            raise ValueError("no earlier source with matching attention type")
        sources.append(matching[-1])
    return sources


def kv_capacity(layer_types, first_shared, tokens, window, batch, kv_heads, head_dim, element_bytes):
    values = (tokens, window, batch, kv_heads, head_dim, element_bytes)
    if any(not isinstance(v, int) or v < 1 for v in values):
        raise ValueError("all capacity dimensions must be positive integers")
    sources = kv_sources(layer_types, first_shared)
    positions = sum(min(tokens, window) if layer_types[i] == "local" else tokens for i in set(sources))
    total_bytes = 2 * batch * kv_heads * head_dim * element_bytes * positions
    return {"sources": sources, "positions": positions, "bytes": total_bytes,
            "MiB": total_bytes / 2**20, "GiB": total_bytes / 2**30}


def causal_read(q, k, v, q_positions=None, k_positions=None, window=None):
    """Single-head exact attention on explicit source K/V, with scale=1.

    No claim of simulating a whole Gemma 3n attention module or its training.
    """
    if q.ndim != 2 or k.ndim != 2 or v.ndim != 2 or q.shape[-1] != k.shape[-1] or len(k) != len(v):
        raise ValueError("incompatible attention arrays")
    qp = torch.arange(len(q)) if q_positions is None else q_positions
    kp = torch.arange(len(k)) if k_positions is None else k_positions
    allowed = kp[None] <= qp[:, None]
    if window is not None:
        if window < 1:
            raise ValueError("window must be positive")
        allowed = allowed & (kp[None] > qp[:, None] - window)
    if bool((~allowed.any(dim=-1)).any()):
        raise ValueError("at least one query has no visible key")
    logits = (q @ k.T).masked_fill(~allowed, -torch.inf)
    probability = torch.softmax(logits, dim=-1)
    return probability @ v, probability
