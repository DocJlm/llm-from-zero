"""Bounded CPU checks of already-read source. No package import or checkpoint.

AST extracts named, read functions only; no constructors/network/upstream scripts.
The fake layers expose masks and tiny arithmetic, not model outputs.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / '.references/llama-family/repos/llama-models/0e0b8c519242d5833d8c11bffc1232b77ad7f301'


def extract(rel, name, cls=None, namespace=None):
    tree = ast.parse((BASE / rel).read_text(encoding='utf8'))
    scope = tree.body
    if cls:
        scope = next(x for x in scope if isinstance(x, ast.ClassDef) and x.name == cls).body
    node = next(x for x in scope if isinstance(x, ast.FunctionDef) and x.name == name)
    node.decorator_list = []
    # Postponed annotations avoid importing any upstream datatypes.
    mod = ast.Module(body=[ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0), node], type_ignores=[])
    ns = {'torch': torch, 'F': F, 'math': math, **(namespace or {})}
    exec(compile(ast.fix_missing_locations(mod), str(BASE / rel), 'exec'), ns)
    return ns[name]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    torch.set_num_threads(1)
    mask_fn = extract('models/llama4/model.py', 'create_chunked_attention_mask')
    mask = mask_fn(6, 3, torch.device('cpu'))
    oracle = torch.tensor([[j <= i and j // 3 == i // 3 for j in range(6)] for i in range(6)])
    assert torch.equal(mask, oracle)
    captured = []

    class Capture:
        def __call__(self, h, pos, freqs, global_mask, local_mask):
            captured.append((pos, global_mask, local_mask))
            return h

    obj = SimpleNamespace(
        args=SimpleNamespace(attention_chunk_size=3),
        tok_embeddings=lambda x: torch.zeros((*x.shape, 2)),
        freqs_cis=torch.ones(16, 1, dtype=torch.complex64),
        layers=[Capture()], norm=lambda x: x, output=lambda x: x,
    )
    forward = extract('models/llama4/model.py', 'forward', 'Transformer',
                      {'create_chunked_attention_mask': mask_fn, 'TransformerOutput': SimpleNamespace})
    for start, length in [(0, 6), (5, 1), (3, 2)]:
        forward(obj, SimpleNamespace(tokens=torch.zeros(1, length, dtype=torch.long),
                                     tokens_position=start, image_embedding=None))
    assert captured[1][1] is None and captured[1][2] is None
    assert list(captured[2][1].shape) == [2, 2]  # K cache would contain 5 positions.
    q = torch.zeros(1, 1, 1, 2, dtype=torch.float64)
    k = torch.zeros(1, 1, 6, 2, dtype=torch.float64)
    v = torch.tensor([0., 0., 0., 3., 3., 3.], dtype=torch.float64).reshape(1, 1, 6, 1)
    actual = F.scaled_dot_product_attention(q, k, v, attn_mask=captured[1][2]).item()
    intended = F.scaled_dot_product_attention(q, k, v, attn_mask=oracle[5:6]).item()
    assert actual == 1.5 and intended == 3.0
    shape_error = None
    try:
        F.scaled_dot_product_attention(torch.zeros(1, 1, 2, 2),
                                      torch.zeros(1, 1, 5, 2), torch.zeros(1, 1, 5, 1),
                                      attn_mask=captured[2][1])
    except RuntimeError as e:
        shape_error = str(e)
    assert shape_error is not None

    # Real read MoE.forward on two scalar experts; float64 closed-form oracle.
    router = torch.tensor([[1., -1.]], dtype=torch.float64, requires_grad=True)
    weights = torch.tensor([1., 2.], dtype=torch.float64, requires_grad=True)
    def experts(z):
        z = z.reshape(2, -1, 1)
        w = weights.reshape(2, 1, 1)
        return (F.silu(z * w) * z).reshape(-1, 1)
    moe = SimpleNamespace(moe_args=SimpleNamespace(top_k=1), router_DE=router,
                          shared_expert=lambda x: x * 0.25, experts=experts)
    moe_forward = extract('models/llama4/moe.py', 'forward', 'MoE',
                          {'reduce_from_model_parallel_region': lambda x: x})
    x = torch.tensor([[[2.], [-1.]]], dtype=torch.float64, requires_grad=True)
    out = moe_forward(moe, x)
    expected, wrong_output_weight = [], []
    for value, w in [(2., 1.), (-1., 2.)]:
        score = abs(value)
        gate = 1. / (1. + math.exp(-score))
        z = gate * value
        expected.append(0.25 * value + (z*w)/(1+math.exp(-z*w))*z)
        wrong_output_weight.append(0.25 * value + gate * ((value*w)/(1+math.exp(-value*w))*value))
    assert torch.allclose(out.flatten(), torch.tensor(expected, dtype=torch.float64), atol=1e-12, rtol=0)
    assert max(abs(a-b) for a,b in zip(expected, wrong_output_weight)) > 0.1
    out.sum().backward()
    assert router.grad is None
    assert torch.equal(x.grad, torch.full_like(x, 0.25))
    assert weights.grad is not None and weights.grad.abs().sum() > 0

    neg = lambda dtype: torch.finfo(dtype).min
    encoder_mask = extract('models/llama3/multimodal/encoder_utils.py', 'build_encoder_attention_mask',
                           namespace={'get_negative_inf_value': neg})
    padded = torch.zeros(1, 1, 8, 2)
    em = encoder_mask(padded, torch.tensor([[1, 1]]), 3, 1, 1)
    assert em[0, 0, 0, 7] == 0  # Real query can attend padding key.
    assert em[0, 0, 7, 7] == torch.finfo(torch.float32).min
    expand = extract('models/llama3/multimodal/encoder_utils.py', 'expand_num_tokens_to_mult8')
    expanded, n = expand(padded)
    assert n == 8 and expanded.shape[-2] == 16
    source_files = ['models/llama4/model.py', 'models/llama4/moe.py', 'models/llama3/multimodal/encoder_utils.py']
    report = {
        'kind': 'constructed CPU arithmetic / AST of read source, not Llama weights or measured capability',
        'torch': torch.__version__,
        'commit': BASE.name,
        'source_sha256': {p: hashlib.sha256((BASE/p).read_bytes()).hexdigest() for p in source_files},
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'chunk_mask_matches_global_position_oracle_on_start_zero': True,
        'decode_position_5_chunk3': {'actual_no_mask': actual, 'same_chunk_oracle': intended},
        'cached_two_token_shape_error': shape_error,
        'moe': {'input_gate_actual': out.detach().flatten().tolist(), 'scalar_oracle': expected,
                'incorrect_output_gate': wrong_output_weight, 'router_gradient': None,
                'input_gradient_shared_only': x.grad.flatten().tolist(), 'expert_gradient': weights.grad.tolist()},
        'vision_padding': {'real_query_to_padding_bias': em[0,0,0,7].item(),
                           'padding_to_padding_bias': em[0,0,7,7].item(),
                           'already_multiple8_added_tokens': n},
        'limits': 'No full model import, CUDA, kernels, checkpoints or production inference engines tested.',
    }
    with args.output.open('x', encoding='utf8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
