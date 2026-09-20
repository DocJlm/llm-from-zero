"""Original CPU arithmetic for K3's MLA/AttnRes ideas, not a K3 model implementation."""
from dataclasses import dataclass
import math

import torch
import torch.nn.functional as F


def finite64(*values):
    for value in values:
        if not isinstance(value, torch.Tensor) or value.dtype != torch.float64 or value.device.type != 'cpu' or not value.numel() or not bool(torch.isfinite(value).all()):
            raise ValueError('Use nonempty finite float64 CPU tensors.')


@dataclass
class MLAInputs:
    latent: torch.Tensor  # [T,R], after any latent normalization
    shared: torch.Tensor  # [T,Ds], shared key branch without rotation
    query_content: torch.Tensor  # [H,T,Dc]
    query_shared: torch.Tensor  # [H,T,Ds]
    key_up: torch.Tensor  # [H,R,Dc]
    value_up: torch.Tensor  # [H,R,Dv]
    gate_logits: torch.Tensor  # [H,T,Dv], current-query output gate


def validate_mla(x):
    finite64(*vars(x).values())
    if x.latent.ndim != 2 or x.shared.ndim != 2 or x.query_content.ndim != 3:
        raise ValueError('Bad latent/shared/query rank.')
    time, rank = x.latent.shape
    heads, query_time, content = x.query_content.shape
    shared = x.shared.shape[-1]
    if x.value_up.ndim != 3:
        raise ValueError('value_up must have rank 3.')
    value = x.value_up.shape[-1]
    expected = [(x.shared, (time, shared)), (x.query_shared, (heads, time, shared)),
                (x.key_up, (heads, rank, content)), (x.value_up, (heads, rank, value)),
                (x.gate_logits, (heads, time, value))]
    if query_time != time or min(time, rank, heads, content, shared, value) < 1 or any(v.shape != shape for v, shape in expected):
        raise ValueError('MLA axis sizes must agree.')
    return heads, time, rank, content, shared, value


def attention_probabilities(scores, causal=True):
    if causal:
        future = torch.ones(scores.shape[-2:], dtype=torch.bool).triu(1)
        scores = scores.masked_fill(future, -torch.inf)
    return scores.softmax(dim=-1)


def expanded_mla(x, causal=True):
    """Materialize per-head K/V, matching the reference representation choice."""
    _, _, _, content, shared, _ = validate_mla(x)
    key = torch.einsum('tr,hrd->htd', x.latent, x.key_up)
    value = torch.einsum('tr,hrv->htv', x.latent, x.value_up)
    scores = (x.query_content @ key.transpose(-1, -2)
              + x.query_shared @ x.shared.T) / math.sqrt(content + shared)
    probabilities = attention_probabilities(scores, causal)
    output = (probabilities @ value) * x.gate_logits.sigmoid()
    return scores, probabilities, output


def compressed_mla(x, causal=True):
    """Absorb K-up into query and apply V-up after weighted latent aggregation."""
    _, _, _, content, shared, _ = validate_mla(x)
    latent_query = x.query_content @ x.key_up.transpose(-1, -2)
    scores = (latent_query @ x.latent.T + x.query_shared @ x.shared.T) / math.sqrt(content + shared)
    probabilities = attention_probabilities(scores, causal)
    latent_sum = probabilities @ x.latent
    output = (latent_sum @ x.value_up) * x.gate_logits.sigmoid()
    return scores, probabilities, output


def prefix(x, length):
    _, time, _, _, _, _ = validate_mla(x)
    if isinstance(length, bool) or not isinstance(length, int) or not 1 <= length <= time:
        raise ValueError('prefix length must be an integer in [1,T].')
    return MLAInputs(x.latent[:length], x.shared[:length], x.query_content[:, :length],
                     x.query_shared[:, :length], x.key_up, x.value_up, x.gate_logits[:, :length])


def depth_attention(sources, query, gain, eps=1e-5):
    """Sources [S,T,D]; normalize only keys, softmax only across depth S."""
    finite64(sources, query, gain)
    if sources.ndim != 3 or query.shape != (sources.shape[-1],) or gain.shape != query.shape:
        raise ValueError('Use [S,T,D] sources and [D] query/gain.')
    if not math.isfinite(eps) or eps <= 0:
        raise ValueError('eps must be finite and positive.')
    keys = sources / torch.sqrt(sources.square().mean(dim=-1, keepdim=True) + eps)
    scores = (keys * gain * query).sum(dim=-1)
    weights = scores.softmax(dim=0)
    mixed = (weights[..., None] * sources).sum(dim=0)
    return mixed, weights, scores


def softmax_summary(scores, values):
    """Per-token stable summary of a nonempty source set: max, exp-sum, value-sum."""
    maximum = scores.max(dim=0).values
    exponentials = torch.exp(scores - maximum)
    return maximum, exponentials.sum(dim=0), (exponentials[..., None] * values).sum(dim=0)


def merge_summaries(left, right):
    lm, le, lv = left
    rm, re, rv = right
    maximum = torch.maximum(lm, rm)
    lf, rf = torch.exp(lm - maximum), torch.exp(rm - maximum)
    total = lf * le + rf * re
    value = lf[..., None] * lv + rf[..., None] * rv
    return maximum, total, value


def block_trace(embedding, contributions, query, block_decoder_layers=1):
    """Trace source bookkeeping using explicit synthetic ATTN/MLP outputs.

    contributions [2*layers,T,D] are supplied constants, not real sublayer predictions.
    Block size counts complete decoder layers, each with two contributions.
    """
    finite64(embedding, contributions, query)
    if embedding.ndim != 2 or contributions.ndim != 3 or contributions.shape[1:] != embedding.shape or contributions.shape[0] % 2:
        raise ValueError('Contributions must contain paired attention/MLP outputs.')
    if isinstance(block_decoder_layers, bool) or not isinstance(block_decoder_layers, int) or block_decoder_layers < 1:
        raise ValueError('block_decoder_layers must be a positive integer.')
    complete, partial, trace = [embedding], None, []
    sublayers_per_block = 2 * block_decoder_layers
    for index, contribution in enumerate(contributions):
        if index and index % sublayers_per_block == 0:
            complete.append(partial)
            partial = None
        sources = complete + ([] if partial is None else [partial])
        mixed, weights, _ = depth_attention(torch.stack(sources), query, torch.ones_like(query))
        trace.append({'sublayer': index, 'sources': len(sources), 'input': mixed.tolist(), 'weights': weights.tolist()})
        partial = contribution if partial is None else partial + contribution
    sources = torch.stack(complete + [partial])
    final, weights, _ = depth_attention(sources, query, torch.ones_like(query))
    return final, sources, trace, weights


def decay_logits(z, a=0.):
    finite64(z)
    if not math.isfinite(a) or abs(a) > 20:
        raise ValueError('This bounded example requires finite |A| <= 20.')
    scale = math.exp(a)
    return -scale * F.softplus(z), -5 * torch.sigmoid(scale * z)


def delta_state(keys, values, alpha, beta):
    """One-head recurrence in key-by-value layout; normalized keys supplied by caller."""
    finite64(keys, values, alpha, beta)
    if keys.ndim != 2 or values.ndim != 2 or keys.shape[0] != values.shape[0] or alpha.shape != keys.shape or beta.shape != (keys.shape[0],):
        raise ValueError('Expected K/alpha [T,Dk], V [T,Dv], beta [T].')
    if bool(((alpha <= 0) | (alpha > 1)).any()) or bool(((beta < 0) | (beta > 1)).any()):
        raise ValueError('Use 0 < alpha <= 1 and 0 <= beta <= 1.')
    state = keys.new_zeros(keys.shape[1], values.shape[1])
    for key, value, retain, strength in zip(keys, values, alpha, beta):
        decayed = retain[:, None] * state
        error = value - key @ decayed
        state = decayed + strength * torch.outer(key, error)
    return state


def situ(gate, up):
    finite64(gate, up)
    if gate.shape != up.shape:
        raise ValueError('Gate/up shapes must match.')
    return 4 * torch.tanh(gate / 4) * gate.sigmoid() * 25 * torch.tanh(up / 25)


def cache_ledger(tokens=1_048_576, batch=1, element_bytes=2):
    if any(isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in (tokens, batch, element_bytes)):
        raise ValueError('Counts must be positive integers.')
    expanded = batch * tokens * 24 * 96 * (128 + 64 + 128) * element_bytes
    compressed = batch * tokens * 24 * (512 + 64) * element_bytes
    # Only recurrent matrix payload; production dtype and snapshots require separate choices.
    state = batch * 69 * 96 * 128 * 128 * 4
    return {'tokens': tokens, 'batch': batch, 'MLA_element_bytes': element_bytes,
            'expanded_MLA_bytes': expanded, 'compressed_MLA_bytes': compressed,
            'expanded_MLA_GiB': expanded / 2**30, 'compressed_MLA_GiB': compressed / 2**30,
            'conditional_KDA_float32_single_state_bytes': state,
            'conditional_KDA_float32_single_state_MiB': state / 2**20}
