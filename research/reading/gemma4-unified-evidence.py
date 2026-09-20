"""Bounded CPU/meta checks of already-read, SHA-pinned source helpers.

No Transformers import, pretrained weights, JAX, GPU or whole-model execution.
AST extraction removes annotations and framework decorators only.
"""
from pathlib import Path
from types import SimpleNamespace
import ast
import hashlib
import json
import math
import numpy as np
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = json.loads((ROOT / 'research/manifests/gemma4-unified.json').read_text(encoding='utf-8'))
CHECKS = []


def check(name, value):
    if not bool(value):
        raise AssertionError(name)
    CHECKS.append(name)


class RemoveAnnotations(ast.NodeTransformer):
    def visit_FunctionDef(self, node):
        node.decorator_list = []
        node.returns = None
        for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
            arg.annotation = None
        if node.args.vararg:
            node.args.vararg.annotation = None
        if node.args.kwarg:
            node.args.kwarg.annotation = None
        return self.generic_visit(node)

    def visit_ClassDef(self, node):
        node.decorator_list = []
        return self.generic_visit(node)


def load_nodes(filename, names, env, methods=None):
    entry = next(x for x in MANIFEST['files'] if x['cache'].endswith('/' + filename))
    raw = (ROOT / entry['cache']).read_bytes()
    check('source SHA: ' + filename, hashlib.sha256(raw).hexdigest() == entry['sha256'])
    tree = ast.parse(raw.decode('utf-8'))
    nodes = [x for x in tree.body if isinstance(x, (ast.ClassDef, ast.FunctionDef)) and x.name in names]
    if methods:
        for cls, method in methods:
            parent = next(x for x in tree.body if isinstance(x, ast.ClassDef) and x.name == cls)
            nodes.append(next(x for x in parent.body if isinstance(x, ast.FunctionDef) and x.name == method))
    module = RemoveAnnotations().visit(ast.Module(body=nodes, type_ignores=[]))
    exec(compile(ast.fix_missing_locations(module), entry['cache'], 'exec'), env)


env = {'torch': torch, 'nn': nn, 'np': np, 'math': math,
       'BaseModelOutputWithPooling': SimpleNamespace}
load_nodes('modeling_gemma4_unified.py',
           {'Gemma4UnifiedRMSNorm', 'Gemma4UnifiedVisionEmbedder',
            'Gemma4UnifiedMultimodalEmbedder', 'get_block_sequence_ids_for_mask'}, env)
load_nodes('image_processing_gemma4_unified.py',
           {'convert_image_to_patches', 'patches_merge', 'pad_along_first_dim',
            'get_aspect_ratio_preserving_size'}, env)
load_nodes('feature_extraction_gemma4_unified.py', set(), env,
           [('Gemma4UnifiedAudioFeatureExtractor', '_extract_waveform_features')])

config_entry = next(x for x in json.loads((ROOT / 'research/manifests/gemma4-configs.json').read_text())['files']
                    if x['repository'] == 'google/gemma-4-12B-it' and x['cache'].endswith('/config.json'))
raw = (ROOT / config_entry['cache']).read_bytes()
check('12B frozen config SHA', hashlib.sha256(raw).hexdigest() == config_entry['sha256'])
cfg = json.loads(raw)
vision, text, audio = [SimpleNamespace(**cfg[key + '_config']) for key in ['vision', 'text', 'audio']]
with torch.device('meta'):
    vis = env['Gemma4UnifiedVisionEmbedder'](vision, text)
    aud = env['Gemma4UnifiedMultimodalEmbedder'](audio, text)
counts = {name: parameter.numel() for name, parameter in vis.named_parameters()}
total = sum(counts.values())
projection = counts['multimodal_embedder.embedding_projection.weight']
check('pixel projection matrix', counts['patch_dense.weight'] == 48 * 48 * 3 * 3840 == 26542080)
check('factorized learned positions', counts['pos_embedding'] == 1120 * 2 * 3840 == 8601600)
check('visual embedding before shared-style multimodal projection', total - projection == 35176704)
check('additional vision output projection', projection == 3840 ** 2 == 14745600)
check('whole visual input module', total == 49922304)
check('audio direct projection', sum(p.numel() for p in aud.parameters()) == 640 * 3840 == 2457600)
check('meta tensors contain no allocated weights', all(p.device.type == 'meta' for p in vis.parameters()))

# Tiny forward through precisely the extracted source layers; separately express each operation.
torch.manual_seed(2718)
tiny_vision = SimpleNamespace(model_patch_size=2, mm_embed_dim=4, mm_posemb_size=5,
                              output_proj_dims=4, rms_norm_eps=1e-6)
tiny_text = SimpleNamespace(hidden_size=6)
tiny = env['Gemma4UnifiedVisionEmbedder'](tiny_vision, tiny_text).double()
with torch.no_grad():
    tiny.pos_embedding.copy_(torch.arange(40, dtype=torch.float64).reshape(5, 2, 4) / 13)
x = torch.randn(1, 3, 12, dtype=torch.float64)
pos = torch.tensor([[[0, 0], [1, 0], [-1, -1]]])
out = tiny(x, pos)


def layer_norm(z, layer):
    center = z - z.mean(-1, keepdim=True)
    return center / torch.sqrt(center.square().mean(-1, keepdim=True) + layer.eps) * layer.weight + layer.bias


h = layer_norm(x, tiny.patch_ln1)
h = h @ tiny.patch_dense.weight.T + tiny.patch_dense.bias
h = layer_norm(h, tiny.patch_ln2)
position_values = torch.stack([tiny.pos_embedding[0, 0] + tiny.pos_embedding[0, 1],
                               tiny.pos_embedding[1, 0] + tiny.pos_embedding[0, 1],
                               torch.zeros(4, dtype=torch.float64)])[None]
h = layer_norm(h + position_values, tiny.pos_norm)
# Source RMSNorm deliberately computes float32, even when module/inputs are float64.
hf = h.float()
rn = (hf / torch.sqrt(hf.square().mean(-1, keepdim=True) + 1e-6)).to(h.dtype)
expected = rn @ tiny.multimodal_embedder.embedding_projection.weight.T
forward_error = (expected - out.pooler_output).abs().max().item()
check('tiny visual input pipeline independent expression', forward_error < 2e-7)
check('padding coordinates do not make final embedding automatically zero', out.pooler_output[0, 2].abs().sum() > 0)

# Synthetic coordinate tensor, not an edited image; merge must equal direct large-patch extraction.
grid = torch.arange(3 * 12 * 18).reshape(3, 12, 18)
small = env['convert_image_to_patches'](grid, 2)
xy = torch.stack(torch.meshgrid(torch.arange(9), torch.arange(6), indexing='xy'), -1).reshape(-1, 2)
merged, merged_xy = env['patches_merge'](small[None], xy[None], 6)
large = env['convert_image_to_patches'](grid, 6)
check('3x3 merge is exact raw-pixel concatenation, not averaging', torch.equal(merged[0], large))
check('merged row-major xy coordinates', merged_xy[0].tolist() == [[0, 0], [1, 0], [2, 0], [0, 1], [1, 1], [2, 1]])
pad, pad_xy = env['pad_along_first_dim'](merged[0], merged_xy[0], 8)
check('padding carries -1 coordinates and zero raw patches', bool((pad[6:] == 0).all() and (pad_xy[6:] == -1).all()))
check('paper resize example', env['get_aspect_ratio_preserving_size'](572, 1024, 16, 90, 3) == (96, 192))
check('thin-image protected bound', env['get_aspect_ratio_preserving_size'](1, 10000, 16, 90, 3) == (48, 480))

wave = np.arange(641, dtype=np.float32)
frames, mask = env['_extract_waveform_features'](SimpleNamespace(audio_samples_per_token=640), wave)
check('641 samples use two raw frames', frames.shape == (2, 640))
check('partial final frame remains valid', mask.tolist() == [True, True] and frames[1, 0] == 640 and np.all(frames[1, 1:] == 0))
for n in [0, 1, 640, 16000, 480000]:
    f, _ = env['_extract_waveform_features'](SimpleNamespace(audio_samples_per_token=640), np.zeros(n))
    check(f'audio frame ceil length {n}', len(f) == math.ceil(n / 640))
types = torch.tensor([[0, 1, 1, 0, 2, 2, 3, 1, 0]])
check('visual runs separated by text/audio form distinct mask blocks',
      env['get_block_sequence_ids_for_mask'](types, torch.device('cpu')).tolist() == [[-1, 0, 0, -1, 1, 1, -1, 2, -1]])

result = {'status': 'passed', 'check_count': len(CHECKS), 'checks': CHECKS,
          'source_revision': MANIFEST['revision'], 'torch': torch.__version__,
          'vision_parameter_counts': counts, 'whole_vision_input_parameters': total,
          'tiny_forward_max_abs_error': forward_error,
          'scope': 'Three selected AST helper groups + config hash; meta counts and tiny CPU expressions only. No full library/model, pretrained weights, tokenizer or GPU execution.'}
Path(__file__).with_suffix('.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'{len(CHECKS)} bounded checks passed; visual input module {total:,} parameters.')
