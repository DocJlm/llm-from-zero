"""Audit the pinned drafter tensor header, then compare its RoPE/attention helpers to a scalar CPU oracle."""
from __future__ import annotations

import ast
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
from types import SimpleNamespace

import torch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFESTS = ROOT / 'research/manifests'


def verified(directory, entry):
    raw = (directory / entry['file']).read_bytes()
    assert len(raw) == entry['bytes'] and sha256(raw).hexdigest() == entry['sha256']
    return raw


def header_audit(header, file_size, config, base):
    size, = struct.unpack('<Q', header[:8])
    assert len(header) == size + 8
    tensors = json.loads(header[8:])
    del tensors['__metadata__']
    cursor = 0
    for name, t in sorted(tensors.items(), key=lambda row: row[1]['data_offsets'][0]):
        start, end = t['data_offsets']
        assert t['dtype'] == 'BF16' and start == cursor
        assert end - start == 2 * math.prod(t['shape']), name
        cursor = end
    assert len(header) + cursor == file_size
    h, dim = config['hidden_size'], config['head_dim']
    kv, q = config['num_key_value_heads'] * dim, config['num_attention_heads'] * dim
    ffn = config['intermediate_size']
    ids = config['target_layer_ids']
    assert len(set(ids)) == len(ids) and all(0 <= i < base['num_hidden_layers'] for i in ids)
    assert h == base['hidden_size']
    expected = {'encoder.fc.weight': [h, h * len(ids)], 'encoder.output_norm_enc.weight': [h], 'norm.weight': [h]}
    per_layer = {'self_attn.q_proj': [q, h], 'self_attn.k_proj': [kv, h], 'self_attn.v_proj': [kv, h],
                 'self_attn.o_proj': [h, q], 'self_attn.q_norm': [dim], 'self_attn.k_norm': [dim],
                 'mlp.gate_proj': [ffn, h], 'mlp.up_proj': [ffn, h], 'mlp.down_proj': [h, ffn],
                 'input_layernorm': [h], 'post_attention_layernorm': [h]}
    for i in range(config['num_hidden_layers']):
        expected.update({f'layers.{i}.{name}.weight': shape for name, shape in per_layer.items()})
    assert expected == {name: t['shape'] for name, t in tensors.items()}
    return dict(tensors=len(tensors), payload_bytes=cursor, serialized_bf16_elements=cursor//2,
                header_bytes=len(header), target_layer_ids=ids, input_projection=expected['encoder.fc.weight'],
                block_size=config['block_size'], layer_types=dict(Counter(config['layer_types'])),
                target_kv_heads=base['num_key_value_heads'], draft_kv_heads=config['num_key_value_heads'])


def load_helpers(code):
    names = {'rotate_half', 'apply_rotary_pos_emb', 'repeat_kv', 'eager_attention_forward'}
    tree = ast.parse(code)
    tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in tree.body} == names
    space = dict(torch=torch, nn=torch.nn)
    exec(compile(tree, 'pinned_glimmer_assistant_helpers', 'exec'), space)
    return space


def rotate(vector, angles):
    half = len(vector)//2
    return [v * math.cos(angles[i % half]) + (-vector[i+half] if i < half else vector[i-half])
            * math.sin(angles[i % half]) for i, v in enumerate(vector)]


def check_case(ops, history, draft, seed):
    # A fully visible, short block with no padding and no persistent cache.
    groups, kv_heads, d = 4, 2, 4
    total = history + draft
    g = torch.Generator().manual_seed(seed)
    def sample(heads, length):
        return torch.randn((1, heads, length, d), generator=g)
    q, k, v = sample(groups*kv_heads, draft), sample(kv_heads, total), sample(kv_heads, total)
    angles = [[i, i/10] for i in range(total)]
    a = torch.tensor([angles], dtype=q.dtype).repeat(1,1,2)
    qr, kr = ops['apply_rotary_pos_emb'](q, k, a.cos(), a.sin())
    out, weights = ops['eager_attention_forward'](SimpleNamespace(num_key_value_groups=groups, training=False),
                                                  qr, kr, v, None, scaling=d**-0.5)
    assert tuple(out.shape) == (1, draft, kv_heads*groups, d)
    error = weight_error = 0.0
    for h in range(groups*kv_heads):
        kv = h//groups
        keys = [rotate(vec, theta) for vec, theta in zip(k[0, kv].tolist(), angles, strict=True)]
        values = v[0, kv].tolist()
        for t in range(draft):
            query = rotate(q[0, h, t].tolist(), angles[history+t])
            logits = [sum(x*y for x,y in zip(query,key,strict=True)) / math.sqrt(d) for key in keys]
            exps = [math.exp(x-max(logits)) for x in logits]
            w = [e/sum(exps) for e in exps]
            ref = [sum(p*vec[col] for p,vec in zip(w,values,strict=True)) for col in range(d)]
            weight_error = max(weight_error, max(abs(x-y) for x,y in zip(w,weights[0,h,t].tolist(),strict=True)))
            error = max(error, max(abs(x-y) for x,y in zip(ref,out[0,t,h].tolist(),strict=True)))
    assert max(weight_error, error) < 2e-6
    return dict(history=history, query_length=draft, key_length=total, seed=seed,
                attention_probabilities=weights.numel(), output_elements=out.numel(),
                max_probability_error=weight_error, max_output_error=error)


def main():
    manifest = json.loads((MANIFESTS/'meta-muse-glimmer-assistant-20261114.json').read_bytes())
    folder = ROOT / manifest['snapshot']
    files = {row['file']: verified(folder, row) for row in manifest['files']}
    c = json.loads(files['Glimmer-assistant--config.json'])
    index = json.loads((MANIFESTS/'meta-muse-open-20261114.json').read_bytes())
    base_model = next(m for m in index['models'] if m['repository'].endswith('/Muse-Glimmer-30B'))
    entry = next(r for r in base_model['files'] if r['file'].endswith('--config.json'))
    base = json.loads(verified(ROOT/index['snapshot'], entry))['text_config']
    head = manifest['safetensors_header']
    shapes = header_audit(verified(folder, head), head['file_bytes'], c, base)
    ops = load_helpers(verified(folder, manifest['implementation']))
    torch.set_num_threads(1)
    cases = [check_case(ops, n, t, 207+n*31+t) for n in (0, 1, 7, 19) for t in (1, 4, c['block_size'])]
    out = dict(model_revision=manifest['revision'], implementation_revision=manifest['implementation']['revision'],
               torch=torch.__version__, device='cpu', dtype='float32', shapes=shapes, cases=cases)
    (HERE/'assistant-results.json').write_bytes((json.dumps(out, indent=2)+'\n').encode())
    print(shapes, 'cases', len(cases), 'max output error', max(row['max_output_error'] for row in cases))


if __name__ == '__main__':
    main()
