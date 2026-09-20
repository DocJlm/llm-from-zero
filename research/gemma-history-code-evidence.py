"""Bounded tests of already-read official definitions, without weights/import side effects."""
import ast
import dataclasses
import enum
import hashlib
import json
import math
from pathlib import Path
import sys
import types
import typing

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references/google-primary/gemma-history-pytorch/014acb7ac4563a5f77c76d7ff98f31b568c16508'
torch.set_num_threads(1)
manifest = json.loads((ROOT / 'research/manifests/gemma-history-pytorch.json').read_text(encoding='utf-8'))
for row in manifest['files']:
    assert hashlib.sha256((ROOT / row['path']).read_bytes()).hexdigest() == row['sha256']

def selected(relative, names, globals_):
    source = (BASE / relative).read_text(encoding='utf-8')
    tree = ast.parse(source)
    body = [node for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in names]
    assert {node.name for node in body} == set(names)
    module = types.ModuleType('gemma_evidence_' + relative.replace('/', '_').replace('.', '_'))
    sys.modules[module.__name__] = module
    module.__dict__.update(globals_)
    body.insert(0, ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0))
    exec(compile(ast.fix_missing_locations(ast.Module(body=body, type_ignores=[])), str(BASE / relative), 'exec'), module.__dict__)
    return module

vision_cfg = selected('gemma/siglip_vision/config.py', ['SiglipVisionModelConfig', 'get_siglip_vision_model_config'],
                      {'dataclasses': dataclasses, 'preprocessor': types.SimpleNamespace(DEFAULT_IMAGE_SIZE=896)})
config_names = ['AttentionType', 'Architecture', 'GemmaConfig', 'get_config_for_7b', 'get_config_for_2b',
                'get_config_for_2b_v2', 'get_config_for_9b', 'get_config_for_27b', 'get_config_for_1b',
                'get_config_for_4b', 'get_config_for_12b', 'get_config_for_27b_v3', 'get_model_config']
cfg = selected('gemma/config.py', config_names,
               {'dataclasses': dataclasses, 'enum': enum, 'torch': torch, 'siglip_vision_config': vision_cfg,
                '_STR_DTYPE_TO_TORCH_DTYPE': {'float32': torch.float32, 'bfloat16': torch.bfloat16}})
model_names = ['RMSNorm', 'Linear', 'Embedding', 'GemmaMLP', 'GemmaAttention', 'GemmaDecoderLayer',
               'Gemma2DecoderLayer', 'GemmaModel', 'precompute_freqs_cis', 'apply_rotary_emb']
model = selected('gemma/model.py', model_names, {'torch': torch, 'nn': nn, 'F': F, 'gemma_config': cfg})
vision = selected('gemma/siglip_vision/siglip_vision_model.py',
                  ['AveragePool2D', 'SiglipAttention', 'SiglipMLP', 'SiglipEncoderBlock', 'SiglipVisionModel'],
                  {'torch': torch, 'nn': nn, 'F': F})

parameters = []
for name in ['2b', '7b', '2b-v2', '9b', '27b', '1b', '4b', '12b', '27b_v3']:
    c = cfg.get_model_config(name, dtype='float32')
    with torch.device('meta'):
        actual = model.GemmaModel(c)
        embedding = model.Embedding(c.vocab_size, c.hidden_size, False)
    actual_count = sum(p.numel() for p in actual.parameters()) + embedding.weight.numel()
    d, f, h, k, hd, layers = c.hidden_size, c.intermediate_size, c.num_attention_heads, c.num_key_value_heads, c.head_dim, c.num_hidden_layers
    norms = 2*d if c.architecture == cfg.Architecture.GEMMA_1 else 4*d
    qk = 2*hd if c.use_qk_norm else 0
    block_count = 2*d*h*hd + 2*d*k*hd + 3*d*f + norms + qk
    algebra = c.vocab_size*d + layers*block_count + d
    assert actual_count == algebra, (name, actual_count, algebra)
    parameters.append({'variant': name, 'text_parameter_count': actual_count, 'vocab_size': c.vocab_size,
                       'single_FFN_branch_width': f, 'max_position_config': c.max_position_embeddings,
                       'local_window': c.sliding_window_size, 'q_scale_denominator': c.query_pre_attn_scalar or hd,
                       'scope': 'Meta-device shape count of this fixed implementation; excludes vision and connector.'})

vc = vision_cfg.get_siglip_vision_model_config()
with torch.device('meta'):
    vm = vision.SiglipVisionModel(vc)
vision_count = sum(p.numel() for p in vm.parameters())
vd, vf, vp, vl = 1152, 4304, 4096, 27
vision_formula = (14*14*3*vd + vd) + vp*vd + vl*(4*(vd*vd+vd) + vd*vf+vf + vf*vd+vd + 4*vd) + 2*vd
assert vision_count == vision_formula

# Explicit actual CPU pooling: each output must average its own 4x4 square, not a flat group of 16.
x = torch.arange(8*8*3, dtype=torch.float64).reshape(1, 64, 3)
pooled = vision.AveragePool2D(None)(x).numpy()
image_grid = x.numpy().reshape(1, 8, 8, 3)
pool_expected = np.stack([image_grid[:, row:row+4, col:col+4].mean(axis=(1, 2)) for row in [0, 4] for col in [0, 4]], axis=1)
assert np.array_equal(pooled, pool_expected)

norm = model.RMSNorm(4)
with torch.no_grad():
    norm.weight.copy_(torch.tensor([.2, -.3, .1, .4]))
nx = torch.tensor([[1., 2., -3., 4.], [0., .1, -.2, .3]])
norm_expected = nx.numpy()/np.sqrt((nx.numpy()**2).mean(axis=-1, keepdims=True)+1e-6)*(1+norm.weight.detach().numpy())
norm_error = float(np.abs(norm(nx).detach().numpy()-norm_expected).max())
assert norm_error < 1e-6

# QK scores: explicit projections and scalar rotations, then softcap followed by mask.
small = dataclasses.replace(cfg.get_model_config('2b-v2', 'float32'), hidden_size=4,
                            num_attention_heads=2, num_key_value_heads=1, head_dim=2,
                            intermediate_size=6, num_hidden_layers=1, sliding_window_size=2,
                            attn_logit_softcapping=1.3)
attention = model.GemmaAttention(small, cfg.AttentionType.LOCAL_SLIDING)
with torch.no_grad():
    attention.qkv_proj.weight.copy_(torch.arange(32).reshape(8, 4)/31-.5)
    attention.o_proj.weight.copy_(torch.eye(4))
hx = torch.tensor([[[1., -.3, .4, .8], [.2, -.9, .1, -.5], [.4, .7, -.8, .6]]])
causal = torch.full((1, 1, 3, 3), -torch.inf).triu(1)
local = causal + torch.full((1, 1, 3, 3), -torch.inf).tril(-2)
freq = model.precompute_freqs_cis(2, 3)
cache = (torch.zeros(1, 3, 1, 2), torch.zeros(1, 3, 1, 2))
out = attention(hx, freq, torch.arange(3), cache, causal, local).detach().numpy()
projected = hx.numpy()[0] @ attention.qkv_proj.weight.detach().numpy().T
qa, ka, va = projected[:, :4].reshape(3, 2, 2).astype(float), projected[:, 4:6].astype(float), projected[:, 6:8].astype(float)
for pos in range(3):
    rotation = np.array([[math.cos(pos), -math.sin(pos)], [math.sin(pos), math.cos(pos)]])
    qa[pos] = qa[pos] @ rotation.T
    ka[pos] = ka[pos] @ rotation.T
expected = np.empty((3, 4))
for query in range(3):
    for head in range(2):
        keys = list(range(max(0, query-1), query+1))
        scores = np.array([1.3*math.tanh(float(qa[query, head] @ ka[key])/math.sqrt(2)/1.3) for key in keys])
        probabilities = np.exp(scores-scores.max()); probabilities /= probabilities.sum()
        expected[query, head*2:head*2+2] = probabilities @ va[keys]
attention_error = float(np.abs(out[0]-expected).max())
assert attention_error < 2e-7, attention_error

# Extract only the image-aware mask method; no vision input, tokenizer file or full model.
multi_tree = ast.parse((BASE / 'gemma/gemma3_model.py').read_text(encoding='utf-8'))
multi_cls = next(n for n in multi_tree.body if isinstance(n, ast.ClassDef))
mask_node = next(n for n in multi_cls.body if isinstance(n, ast.FunctionDef) and n.name == 'create_attention_mask')
mask_ns = {'torch': torch, 'nn': nn}
exec(compile(ast.fix_missing_locations(ast.Module(body=[mask_node], type_ignores=[])), 'read-mask-method', 'exec'), mask_ns)
fake = types.SimpleNamespace(tokenizer=types.SimpleNamespace(image_token_placeholder_id=99), config=types.SimpleNamespace(sliding_window_size=2))
ids = torch.tensor([[1, 99, 99, 2, 99, 99, 3]])
full_mask, local_mask = mask_ns['create_attention_mask'](fake, ids, 7)
labels = [0, 1, 1, 0, 2, 2, 0]
expected_mask = torch.tensor([[k <= q or (labels[q] > 0 and labels[q] == labels[k]) for k in range(7)] for q in range(7)])
assert torch.equal(full_mask[0, 0], expected_mask)
expected_local = expected_mask & torch.tensor([[k >= q-1 for k in range(7)] for q in range(7)])
assert torch.equal(local_mask[0, 0], expected_local)

record = {'date': '2026-09-20', 'commit': '014acb7ac4563a5f77c76d7ff98f31b568c16508',
          'parameters': parameters, 'vision_parameters': vision_count, 'pooling_shape': list(pooled.shape),
          'RMSNorm_max_abs_error': norm_error, 'attention_max_abs_error': attention_error,
          'image_block_mask_entries_checked': 98,
          'scope': 'Selected already-read AST definitions only; meta-device shapes and tiny CPU arithmetic, no model weights, tokenizer, full generation, GPU or throughput measurement.'}
(ROOT / 'research/reading/gemma-history-code-evidence.json').write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(record, ensure_ascii=False, indent=2))
