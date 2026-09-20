"""CPU evidence from bounded, already-read source nodes; never imports upstream packages."""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Optional, Tuple

import torch
from torch import nn
from torch.nn import functional as F

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / '.references/olmo-family/olmo-core'


def extract(path, names, *, parent=None, namespace=None):
    tree = ast.parse(path.read_text(encoding='utf8'))
    body = tree.body
    if parent:
        body = next(n for n in body if isinstance(n, ast.ClassDef) and n.name == parent).body
    selected = [n for n in body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]
    assert len(selected) == len(names)
    for node in selected:
        node.decorator_list = []
    ns = dict(torch=torch, nn=nn, F=F, Optional=Optional, Tuple=Tuple)
    ns.update(namespace or {})
    module = ast.Module(body=[ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0), *selected], type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(path), 'exec'), ns)
    return {name: ns[name] for name in names}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output exists; choose a new path')
    torch.set_num_threads(1)
    records = [json.loads(line) for filename in ['olmo-core-reading.jsonl', 'olmo-core-supplement-reading.jsonl']
               for line in (ROOT/'research/reading'/filename).read_text(encoding='utf8').splitlines()]
    for row in records:
        assert sha256((ROOT/row['path']).read_bytes()).hexdigest() == row['sha256']

    old_path = ROOT/'.references/olmo-family/olmo-code/olmo/train.py'
    old = extract(old_path, ['cross_entropy_loss'])['cross_entropy_loss']
    new = extract(CORE/'src/olmo_core/nn/functional/cross_entropy_loss.py', ['cross_entropy_loss'])['cross_entropy_loss']
    values = torch.tensor([[0., math.log(2.), math.log(3.)], [math.log(2.),0.,0.], [1.,-1.,2.]], dtype=torch.float64)
    targets = torch.tensor([2, -100, 0])
    lam = .01
    loss_rows = {}
    for name, function in [('old', old), ('core', new)]:
        x = values.clone().requires_grad_(True)
        ce, z = function(x, targets, reduction='mean', compute_z_loss=True, z_loss_multiplier=lam)
        gradient, = torch.autograd.grad(z, x)
        denom = 3 if name == 'old' else 2
        oracle = []
        for row, target in zip(values.tolist(), targets.tolist()):
            total = sum(math.exp(v) for v in row)
            oracle.append([0. if target == -100 else 2*lam*math.log(total)*(math.exp(v)/total)/denom for v in row])
        difference = (gradient-torch.tensor(oracle,dtype=torch.float64)).abs().max().item()
        assert difference < 1e-8
        _, unmasked = function(values, targets, reduction='none', compute_z_loss=True, z_loss_multiplier=lam)
        assert unmasked[1].item() > 0
        loss_rows[name] = dict(ce=ce.item(), z=z.item(), z_gradient=gradient.tolist(), max_analytic_gradient_error=difference,
                               ignored_row_z_with_none=unmasked[1].item(), denominator=denom)
    assert abs(loss_rows['core']['z']/loss_rows['old']['z']-1.5) < 1e-6

    # Real fixed RMSNorm module, run in double for this arithmetic check.
    norm_classes = extract(CORE/'src/olmo_core/nn/layer_norm.py', ['LayerNorm','RMSNorm'])
    RMSNorm = norm_classes['RMSNorm']
    q = torch.tensor([1.,2.,10.,20.], dtype=torch.float64, requires_grad=True)
    norm_full = RMSNorm(size=4, bias=False, full_precision=False, dtype=torch.float64, eps=1e-6)
    norm_head = RMSNorm(size=2, bias=False, full_precision=False, dtype=torch.float64, eps=1e-6)
    whole = norm_full(q)
    heads = norm_head(q.view(2,2)).view(4)
    manual = torch.tensor([v/math.sqrt((1+4+100+400)/4+1e-6) for v in q.tolist()], dtype=torch.float64)
    assert torch.allclose(whole,manual,atol=1e-15,rtol=0)
    assert (whole-heads).abs().max().item() > .5
    grad, = torch.autograd.grad(whole[0],q)
    assert grad[2].abs().item() > 0
    headgrad, = torch.autograd.grad(heads[0],q)
    assert headgrad[2:].abs().max().item() == 0

    # Exact already-read reordered forward versus independent scalar arithmetic.
    forward = extract(CORE/'src/olmo_core/nn/transformer/block.py', ['forward'],parent='ReorderedNormTransformerBlock')['forward']
    ResidualStream = extract(CORE/'src/olmo_core/nn/residual_stream.py', ['ResidualStream'])['ResidualStream']
    block = SimpleNamespace(attention=lambda x, **kw: 2*x,
                            attention_norm=lambda x: x.square(), feed_forward=lambda x: 3*x,
                            feed_forward_norm=lambda x: x+1,
                            attention_residual_stream=ResidualStream(),feed_forward_residual_stream=ResidualStream())
    x = torch.tensor([.5, 1.], dtype=torch.float64)
    y = forward(block,x)
    expected = torch.tensor([4*(v+4*v*v)+1 for v in x.tolist()],dtype=torch.float64)
    wrong = torch.tensor([v+4*v*v+3*v+1 for v in x.tolist()],dtype=torch.float64)
    assert torch.equal(y,expected) and not torch.equal(y,wrong)

    Window = extract(CORE/'src/olmo_core/nn/attention/__init__.py',['SlidingWindowAttentionConfig'],namespace={'Config':object})['SlidingWindowAttentionConfig']
    windows = Window()
    windows.pattern=[4096,4096,4096,-1]
    windows.force_full_attention_on_first_layer=False
    windows.force_full_attention_on_last_layer=True
    pattern=[windows._get_window_size(i,10) for i in range(10)]
    assert pattern == [4096,4096,4096,-1,4096,4096,4096,-1,4096,-1]

    # Directory metadata proves only the fixed source-tree layout, not historical runtime mounts.
    paths={row['path'] for row in json.loads((ROOT/'.references/olmo-family/olmo-core-tree.json').read_text(encoding='utf8'))['tree']}
    assert 'src/scripts/train/anneal/dolmino100.txt' not in paths
    assert 'src/scripts/train/OLMo2/anneal/dolmino100.txt' in paths
    result = dict(scope='CPU selected source nodes only; no upstream import, GPU, real weights or historical run claims',
                  sources_verified=len(records),losses=loss_rows,
                  norm=dict(full=whole.tolist(),per_head=heads.tolist(),full_first_coordinate_gradient=grad.tolist(),per_head_first_coordinate_gradient=headgrad.tolist()),
                  reordered=dict(output=y.tolist(),independent=expected.tolist(),wrong_old_input=wrong.tolist()),
                  window_pattern=pattern,missing_anneal_path_confirmed=True)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf8') as out: json.dump(result,out,ensure_ascii=False,indent=2)
    print(json.dumps(dict(passed=True,sources=len(records),max_analytic_z_error=max(r['max_analytic_gradient_error'] for r in loss_rows.values()))))


if __name__ == '__main__':
    main()
