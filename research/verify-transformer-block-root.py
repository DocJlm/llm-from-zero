"""Compare the teaching decoder with torch's separate TransformerEncoderLayer.

EncoderLayer with an explicit causal mask is used as a decoder-only block:
there is no source-sequence cross attention. No training or downloaded weights.
"""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import sys

import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'labs/28-transformer-block/decoder.py'
spec = importlib.util.spec_from_file_location('block_under_review', SOURCE)
lab = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = lab
spec.loader.exec_module(lab)
lab.configure_cpu()


def reference_for(model):
    c = model.config
    blocks = nn.ModuleList()
    for original in model.blocks:
        block = nn.TransformerEncoderLayer(c.width, c.heads, c.hidden, dropout=0,
                    activation='gelu', layer_norm_eps=c.eps, batch_first=True,
                    norm_first=True, dtype=torch.float64).eval()
        with torch.no_grad():
            block.self_attn.in_proj_weight.copy_(original.attention.qkv.weight)
            block.self_attn.in_proj_bias.copy_(original.attention.qkv.bias)
        block.self_attn.out_proj.load_state_dict(original.attention.out.state_dict())
        block.linear1.load_state_dict(original.ffn.up.state_dict())
        block.linear2.load_state_dict(original.ffn.down.state_dict())
        block.norm1.load_state_dict(original.norm1.state_dict())
        block.norm2.load_state_dict(original.norm2.state_dict())
        blocks.append(block)
    return blocks, copy.deepcopy(model.final_norm), copy.deepcopy(model.head)


records = []
for width, heads, hidden, layers in [(4, 1, 7, 1), (6, 3, 9, 2), (8, 2, 32, 2)]:
    for time in [1, 3, 5]:
        for tied in [False, True]:
            cfg = lab.Config(width=width, heads=heads, hidden=hidden, layers=layers, tie_weights=tied)
            model = lab.TinyDecoder(cfg).eval()
            blocks, norm, head = reference_for(model)
            source = torch.randn(2, time, width, dtype=torch.float64)
            x = source.clone().requires_grad_()
            y = source.clone().requires_grad_()
            actual = model.forward_hidden(x)
            # PyTorch bool attention mask uses True for forbidden positions.
            forbidden = torch.ones(time, time, dtype=torch.bool).triu(1)
            expected = y
            for block in blocks:
                expected = block(expected, src_mask=forbidden)
            expected = head(norm(expected))
            torch.testing.assert_close(actual, expected, rtol=1e-10, atol=1e-12)
            probe = torch.randn_like(actual)
            actual.backward(probe)
            expected.backward(probe)
            torch.testing.assert_close(x.grad, y.grad, rtol=1e-9, atol=1e-11)
            gradients = [(model.head.weight.grad, head.weight.grad),
                         (model.final_norm.weight.grad, norm.weight.grad)]
            for original, block in zip(model.blocks, blocks):
                gradients += [
                    (original.attention.qkv.weight.grad, block.self_attn.in_proj_weight.grad),
                    (original.attention.out.weight.grad, block.self_attn.out_proj.weight.grad),
                    (original.ffn.up.weight.grad, block.linear1.weight.grad),
                    (original.ffn.down.weight.grad, block.linear2.weight.grad),
                    (original.norm1.weight.grad, block.norm1.weight.grad),
                    (original.norm2.weight.grad, block.norm2.weight.grad),
                ]
            for left, right in gradients:
                torch.testing.assert_close(left, right, rtol=1e-9, atol=1e-11)
            records.append(dict(width=width, heads=heads, hidden=hidden, layers=layers,
                time=time, tied=tied, forward_max_error=float((actual-expected).detach().abs().max()),
                hidden_gradient_max_error=float((x.grad-y.grad).abs().max()),
                parameter_gradient_max_error=max(float((a-b).abs().max()) for a,b in gradients)))

# The tied parameter receives both lookup and head contributions. Match their sum
# against two equal-valued but distinct parameters in an otherwise identical model.
tied = lab.TinyDecoder(lab.Config(tie_weights=True))
untied = lab.TinyDecoder(lab.Config())
untied.load_state_dict(tied.state_dict())
ids, targets = lab.make_batch()
lab.language_loss(tied(ids), targets).backward()
lab.language_loss(untied(ids), targets).backward()
combined = untied.token_embedding.weight.grad + untied.head.weight.grad
torch.testing.assert_close(tied.token_embedding.weight.grad, combined, rtol=1e-11, atol=1e-12)

report = dict(date='2026-09-20', device='cpu', torch=torch.__version__, dtype='float64',
    code_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    comparison='18 cases against torch.nn.TransformerEncoderLayer, causal mask, norm_first=True',
    cases=records, tied_gradient_sum_max_error=float((tied.token_embedding.weight.grad-combined).abs().max()),
    scope='Forward, hidden and parameter gradients; no optimizer update, performance benchmark or language quality measurement.')
(ROOT / 'research/reading/transformer-block-root-validation.json').write_text(
    json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(dict(cases=len(records), max_forward=max(x['forward_max_error'] for x in records),
                     max_gradient=max(x['parameter_gradient_max_error'] for x in records),
                     tied_gradient_sum_max_error=report['tied_gradient_sum_max_error'])))
