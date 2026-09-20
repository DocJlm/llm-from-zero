"""Original CPU mechanism experiment; no training, network or default writes."""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
import hashlib
import json
import math
from pathlib import Path
import platform

import torch

HERE = Path(__file__).resolve().parent


def positive_int(value, name):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


@dataclass(frozen=True)
class Shape:
    width: int = 6
    query_heads: int = 4
    kv_heads: int = 2
    key_width: int = 4
    value_width: int = 3
    rope_base: float = 10000.0
    rope_scale: float = 1.0

    def __post_init__(self):
        for name in ('width', 'query_heads', 'kv_heads', 'key_width', 'value_width'):
            positive_int(getattr(self, name), name)
        if self.query_heads % self.kv_heads:
            raise ValueError('query_heads must be divisible by kv_heads')
        if self.key_width % 2:
            raise ValueError('RoPE requires even key_width in this lab')
        for name, lower in [('rope_base', 1), ('rope_scale', 0)]:
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f'{name} must be a finite number')
            if not math.isfinite(value) or value <= lower:
                raise ValueError(f'{name} must be > {lower}')

    def signature(self):
        return tuple(getattr(self, n) for n in self.__dataclass_fields__)


def head_map(shape):
    return torch.arange(shape.query_heads) // (shape.query_heads // shape.kv_heads)


def rope(tensor, positions, base=10000.0, scale=1.0):
    """[B,H,T,D], adjacent pairs; positions are absolute integer indices.

    Fractional PI coordinates are formed internally as positions/scale.
    The function does not mutate its input or rotate V.
    """
    if tensor.ndim != 4 or tensor.shape[-1] % 2 or tensor.shape[-1] == 0:
        raise ValueError('rope input must be [B,H,T,even D]')
    if len(positions) != tensor.shape[2]:
        raise ValueError('position count must match time dimension')
    if any(type(p) is not int or p < 0 for p in positions):
        raise ValueError('positions must be nonnegative integers')
    if not math.isfinite(base) or base <= 1 or not math.isfinite(scale) or scale <= 0:
        raise ValueError('invalid RoPE base or scale')
    freq = base ** (-torch.arange(0, tensor.shape[-1], 2, dtype=tensor.dtype) / tensor.shape[-1])
    angle = torch.tensor(positions, dtype=tensor.dtype)[:, None] * freq[None, :] / scale
    c, s = angle.cos()[None, None], angle.sin()[None, None]
    even, odd = tensor[..., 0::2], tensor[..., 1::2]
    return torch.stack((even*c-odd*s, even*s+odd*c), dim=-1).flatten(-2)


def project(x, weights, shape):
    if x.device.type != 'cpu' or x.dtype != torch.float64 or x.ndim != 3:
        raise ValueError('x must be a CPU float64 tensor of shape [B,T,width]')
    b, t, d = x.shape
    if b == 0 or t == 0 or d != shape.width or not torch.isfinite(x).all():
        raise ValueError('x has empty, incorrect or nonfinite values')
    expected = {'q': (shape.query_heads*shape.key_width, d),
                'k': (shape.kv_heads*shape.key_width, d),
                'v': (shape.kv_heads*shape.value_width, d),
                'o': (d, shape.query_heads*shape.value_width)}
    if set(weights) != set(expected):
        raise ValueError('weights must contain exactly q/k/v/o')
    for name, dims in expected.items():
        w = weights[name]
        if w.shape != dims or w.dtype != x.dtype or w.device != x.device or not torch.isfinite(w).all():
            raise ValueError(f'invalid {name} weight; expected {dims} CPU float64 finite')
    def one(name, heads, channels):
        return (x @ weights[name].T).reshape(b, t, heads, channels).transpose(1, 2)
    return (one('q', shape.query_heads, shape.key_width),
            one('k', shape.kv_heads, shape.key_width),
            one('v', shape.kv_heads, shape.value_width))


def attention_core(q, k, v, query_positions, key_positions, mapping):
    # index_select materializes expanded temporary tensors; the stored cache stays compact.
    expanded_k, expanded_v = k.index_select(1, mapping), v.index_select(1, mapping)
    scores = q @ expanded_k.transpose(-1, -2) / math.sqrt(q.shape[-1])
    allowed = torch.tensor(key_positions)[None, :] <= torch.tensor(query_positions)[:, None]
    if not allowed.any(dim=-1).all():
        raise ValueError('every query must have at least one visible key')
    probs = torch.softmax(scores.masked_fill(~allowed, -torch.inf), dim=-1)
    return probs @ expanded_v, probs


@dataclass(frozen=True)
class Cache:
    key: torch.Tensor
    value: torch.Tensor
    positions: tuple[int, ...]
    signature: tuple


def forward(x, weights, shape, start=0, cache=None, fault=None):
    """Append one chunk; returned cache is a new object, with no detach/in-place update.

    fault is an explicitly labelled counterexample, not a supported inference mode.
    Causal visibility always uses absolute indices, even in the wrong-phase example.
    """
    if type(start) is not int or start < 0:
        raise ValueError('start must be a nonnegative integer')
    if fault not in (None, 'reset_phase', 'rotate_cache_twice'):
        raise ValueError('unknown fault')
    q, k, v = project(x, weights, shape)
    positions = tuple(range(start, start+x.shape[1]))
    if cache is not None:
        if cache.signature != shape.signature():
            raise ValueError('cache configuration changed: recompute history')
        if not cache.positions or start != cache.positions[-1]+1:
            raise ValueError('cache append must continue absolute positions')
        if cache.key.shape != (x.shape[0], shape.kv_heads, len(cache.positions), shape.key_width):
            raise ValueError('cache key shape mismatch')
        if cache.value.shape != (x.shape[0], shape.kv_heads, len(cache.positions), shape.value_width):
            raise ValueError('cache value shape mismatch')
        if cache.key.dtype != x.dtype or cache.value.dtype != x.dtype:
            raise ValueError('cache dtype mismatch')
    phase_positions = tuple(range(x.shape[1])) if fault == 'reset_phase' else positions
    q = rope(q, phase_positions, shape.rope_base, shape.rope_scale)
    k = rope(k, phase_positions, shape.rope_base, shape.rope_scale)
    if cache is not None:
        old_k = cache.key
        if fault == 'rotate_cache_twice':
            old_k = rope(old_k, cache.positions, shape.rope_base, shape.rope_scale)
        k, v = torch.cat((old_k, k), dim=2), torch.cat((cache.value, v), dim=2)
        key_positions = cache.positions + positions
    else:
        key_positions = positions
    out, probs = attention_core(q, k, v, positions, key_positions, head_map(shape))
    merged = out.transpose(1, 2).reshape(x.shape[0], x.shape[1], -1)
    return merged @ weights['o'].T, Cache(k, v, key_positions, shape.signature()), probs


def chunked(x, weights, shape, chunks, fault=None):
    if not chunks or any(type(t) is not int or t <= 0 for t in chunks) or sum(chunks) != x.shape[1]:
        raise ValueError('positive chunk sizes must sum to sequence length')
    cache, outputs, start = None, [], 0
    for size in chunks:
        out, cache, _ = forward(x[:, start:start+size], weights, shape, start, cache, fault)
        outputs.append(out)
        start += size
    return torch.cat(outputs, dim=1), cache


def make_inputs(config):
    shape = Shape(**{k: config[k] for k in Shape.__dataclass_fields__})
    g = torch.Generator(device='cpu').manual_seed(config['seed'])
    def random(*dims):
        return torch.randn(*dims, generator=g, dtype=torch.float64) * 0.4
    x = random(config['batch'], config['length'], shape.width)
    weights = {'q': random(shape.query_heads*shape.key_width, shape.width),
               'k': random(shape.kv_heads*shape.key_width, shape.width),
               'v': random(shape.kv_heads*shape.value_width, shape.width),
               'o': random(shape.width, shape.query_heads*shape.value_width)}
    return x, weights, shape


def expanded_mha(weights, shape):
    mapping = head_map(shape)
    copied = {k: v.clone() for k, v in weights.items()}
    copied['k'] = weights['k'].reshape(shape.kv_heads, shape.key_width, shape.width).index_select(0, mapping).flatten(0, 1)
    copied['v'] = weights['v'].reshape(shape.kv_heads, shape.value_width, shape.width).index_select(0, mapping).flatten(0, 1)
    return copied, replace(shape, kv_heads=shape.query_heads)


def budget(shape, batch, length, bytes_per_element=2):
    for name, value in [('batch', batch), ('length', length), ('bytes', bytes_per_element)]:
        positive_int(value, name)
    d,h,g,k,v = shape.width,shape.query_heads,shape.kv_heads,shape.key_width,shape.value_width
    params = d*(h*k + g*k + g*v + h*v)
    pairs = length*(length+1)//2
    return dict(kv_heads=g, head_map=head_map(shape).tolist(), parameters=params,
                projection_forward_flops=2*batch*length*params,
                full_square_attention_core_flops=2*batch*h*length*length*(k+v),
                ideal_causal_attention_core_flops=2*batch*h*pairs*(k+v),
                compact_cache_elements=batch*length*g*(k+v),
                cache_bytes=batch*length*g*(k+v)*bytes_per_element,
                bytes_per_element=bytes_per_element,
                expanded_kv_temporary_elements=batch*length*h*(k+v),
                score_elements=batch*h*length*length)


def averaging_counterexample():
    # Last causal query; two visible positions, dk=1, independent head queries both 1.
    score = torch.tensor([[0.,2.],[2.,0.]], dtype=torch.float64)
    values = torch.tensor([0.,1.], dtype=torch.float64)
    before = torch.softmax(score, dim=-1) @ values
    after = torch.softmax(score.mean(dim=0), dim=-1) @ values
    return dict(queries=[1.,1.], keys=score.tolist(), values=values.tolist(),
                original_outputs=before.tolist(), averaged_outputs=[after.item()]*2)


def error(a, b):
    return (a-b).abs().max().item()


def experiment(config):
    torch.set_num_threads(1)
    x, weights, shape = make_inputs(config)
    y, cache, probs = forward(x, weights, shape)
    yc, _ = chunked(x, weights, shape, config['chunks'])
    yt, _ = chunked(x, weights, shape, [1]*x.shape[1])
    wrong, _ = chunked(x, weights, shape, config['chunks'], 'reset_phase')
    twice, _ = chunked(x, weights, shape, config['chunks'], 'rotate_cache_twice')
    wm, sm = expanded_mha(weights, shape)
    ym, _, _ = forward(x, wm, sm)
    shifted, _, _ = forward(x, weights, shape, start=11)
    pi_shape = replace(shape, rope_scale=2.0)
    pi, _, _ = forward(x, weights, pi_shape)
    pi_c, _ = chunked(x, weights, pi_shape, config['chunks'])
    xf, xc = x.clone().requires_grad_(True), x.clone().requires_grad_(True)
    yf = forward(xf, weights, shape)[0]
    yg = chunked(xc, weights, shape, config['chunks'])[0]
    yf.square().sum().backward()
    yg.square().sum().backward()
    causal_x = x.clone().requires_grad_(True)
    forward(causal_x, weights, shape)[0][0,3].sum().backward()
    scalar_x = x.clone().requires_grad_(True)
    forward(scalar_x, weights, shape)[0][0,5,1].backward()
    idx, h = (0,1,2), 1e-5
    xp, xn = x.clone(), x.clone()
    xp[idx] += h
    xn[idx] -= h
    numerical = ((forward(xp, weights, shape)[0][0,5,1]-forward(xn, weights, shape)[0][0,5,1])/(2*h)).item()
    return dict(config=config, inputs=x.tolist(), weights={k:v.tolist() for k,v in weights.items()},
                output=y.tolist(), probabilities=probs.tolist(),
                cache=dict(key=cache.key.tolist(),value=cache.value.tolist(),positions=list(cache.positions)),
                comparisons=dict(chunked_error=error(y,yc),one_token_error=error(y,yt),
                                 copied_mha_error=error(y,ym),common_position_shift_error=error(y,shifted),
                                 reset_position_error=error(y,wrong),double_rotation_error=error(y,twice),
                                 pi_chunked_error=error(pi,pi_c),pi_changes_output=error(y,pi),
                                 gradient_chunked_error=error(xf.grad,xc.grad),
                                 future_input_gradient_max=causal_x.grad[0,4:].abs().max().item()),
                input_gradient=xf.grad.tolist(),
                numerical_gradient=dict(output_index=[0,5,1],input_index=list(idx),step=h,
                                        analytic=scalar_x.grad[idx].item(),central_difference=numerical),
                averaging_counterexample=averaging_counterexample(),
                budget=[budget(replace(shape,kv_heads=g),config['batch'],config['length']) for g in (1,2,4)],
                pi_positions=dict(old_length=4,new_length=8,scale=2,positions=[i/2 for i in range(8)]),
                boundary='Constructed CPU float64 mechanism calculations; no training, task accuracy, GPU timing or measured GPU memory.')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_new(report, output):
    destination = Path(output).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    with (destination/'report.json').open('x',encoding='utf-8') as f:
        json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
    return destination


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,help='new directory only; omitted = no writes')
    args=parser.parse_args()
    config=json.loads((HERE/'config.json').read_text(encoding='utf-8'))
    report=experiment(config)
    report['provenance']=dict(python=platform.python_version(),torch=torch.__version__,
                              source_sha256=digest(__file__),config_sha256=digest(HERE/'config.json'))
    if args.output is not None:
        try:
            where=save_new(report,args.output)
        except FileExistsError:
            parser.exit(2,f'Output already exists; choose a new directory: {args.output}\n')
        print(f'Saved: {where}')
    print(json.dumps(report['comparisons'],ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
