"""Exercise the three original codebook classes on synthetic latents on CPU."""
import argparse
import ast
import __future__
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import torch
from torch import nn
from torch.nn import functional as F
from einops import rearrange

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'labs/171-codec-packing'))
from run import pack, unpack

manifest = json.loads((ROOT/'research/manifests/voxtral-tts-figures-code-20261114.json').read_bytes())
file = 'vllm_omni--model_executor--models--voxtral_tts--voxtral_tts_audio_tokenizer.py'
src = ROOT/manifest['snapshot']/file
raw = src.read_bytes()
assert sha256(raw).hexdigest() == manifest['files'][file]['sha256']
tree = ast.parse(raw)
classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and
           n.name in ('SemanticCodebook', 'AcousticCodebook', 'MistralAudioCodebook')]
assert len(classes) == 3
scope = dict(torch=torch, nn=nn, F=F, rearrange=rearrange)
exec(compile(ast.Module(body=classes, type_ignores=[]), str(src), 'exec',
             flags=__future__.annotations.compiler_flag), scope)

args = SimpleNamespace(semantic_codebook_size=8192, semantic_dim=256, acoustic_codebook_size=21, acoustic_dim=36)
book = scope['MistralAudioCodebook'](args)
torch.set_num_threads(1)
with torch.inference_mode():
    # Synthetic rows with distinct first 13 coordinates ensure the nearest row is known.
    table = book.semantic_codebook.embedding_sum
    table[:, :13] = ((torch.arange(8192)[:, None] >> torch.arange(13)) & 1).float()
    labels = [0, 1, 42, 4096, 8191, 42]
    semantics = table[labels].T.unsqueeze(0)
    # Cover every possible acoustic code, including both saturation values.
    expected = (torch.arange(36)[:, None] + torch.arange(len(labels))) % 21
    scaled = ((expected.float() - 10)/10).clamp(-.99999, .99999)
    latent = torch.cat((semantics, torch.atanh(scaled).unsqueeze(0)), dim=1)
    codes = book.encode(latent)
    assert codes.shape == (1, 37, 6)
    assert codes[0, 0].tolist() == labels and torch.equal(codes[0, 1:], expected)
    back = book.decode(codes)
    assert torch.equal(semantics, back[:, :256])
    assert torch.allclose(back[0, 256:], (expected.float()-10)/10, atol=2e-7)
    probe = torch.tensor([-.2, -.02, .01, .02, .2]).reshape(1, 1, -1)
    probe_codes = book.acoustic_codebook.encode(probe)
    assert probe_codes.flatten().tolist() == [8, 10, 10, 10, 12]
    frames = codes[0].T.tolist()
    packed = {}
    for mode in ('fields', 'rank'):
        payload = pack(frames, mode)
        assert unpack(payload, len(frames), mode) == frames
        packed[mode] = dict(bytes=len(payload), sha256=sha256(payload).hexdigest())
    result = dict(scope='Upstream codebook classes on CPU; original synthetic semantic weights and latents; no waveform generation.',
                  source_sha256=sha256(raw).hexdigest(), torch=torch.__version__, input_shape=list(latent.shape),
                  code_shape=list(codes.shape), frames=frames, levels=sorted(set(expected.flatten().tolist())),
                  probe_codes=probe_codes.flatten().tolist(), packed=packed)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, required=True)
out = parser.parse_args().output
out.write_bytes((json.dumps(result, indent=2)+'\n').encode())
print(result['input_shape'], result['code_shape'], packed)
