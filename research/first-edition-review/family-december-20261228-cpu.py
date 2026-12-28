"""Test the two hand-checked selector functions in isolation. Supply a pinned file."""
import ast
import hashlib
import json
from pathlib import Path
import sys

import torch
from torch.nn import functional as F

source = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(source).hexdigest() != "bf8a5fd82154d3c65a1004e14125138655f08b85b54d2907d62c22d213feaa95":
    raise ValueError("expected the exact Hy4.1 Flash source checked in the reading log")
torch.set_num_threads(1)
funcs = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and
         n.name in {"select_topk_indices", "select_compression_indices"}]
assert [(n.lineno, n.end_lineno) for n in funcs] == [(312, 321), (324, 381)]
# Do not import the upstream module, its dependencies, or run its decorators.
scope = {"torch": torch, "F": F}
exec(compile("from __future__ import annotations\n" + ast.unparse(ast.Module(body=funcs, type_ignores=[])),
             "<pinned selector>", "exec"), scope)
select = scope["select_compression_indices"]


def query(n):
    # Increasing scores make the earliest group the first one to be dropped.
    scores = torch.arange(n // 4, dtype=torch.float32).reshape(1, 1, -1)
    mask = torch.arange(n + 1).reshape(1, -1)
    slots = select(scores, mask, 2048, 4).flatten()
    live = slots[slots >= 0].tolist()
    cut = 4 * max(0, (n - 1) // 4 - 511)
    assert slots.numel() == 2048 and sorted(live) == list(range(cut, n)), n
    return [n, min(live) + 1, len(live), int((slots == -1).sum())]


cases = [query(n) for n in [1, 3, 4, 5, *range(2045, 2054), 4097]]
# With padding at physical offsets 0 and 3, ranks need remapping.
mask = torch.tensor([[0, 0, 1, 2, 2, 3, 4, 5]])
assert select(torch.tensor([[[1., 2.]]]), mask, 4, 2).tolist() == [[[4, 5, 6, -1]]]

# Independent scalar toy for joint softmax, no GLM code or checkpoint loaded.
values = torch.tensor([2, 4, 6, 10, 18], dtype=torch.float64)
rows = []
for factor in [1, 2, 4, 8]:
    logits = torch.tensor([1, 1, 1, factor, 1], dtype=torch.float64).log()
    weights = logits.softmax(0)
    actual = float(weights @ values)
    assert abs(actual - (30 + 10 * factor) / (4 + factor)) < 1e-12
    rows.append([factor, round(actual, 6)])
print(json.dumps({"torch": torch.__version__, "device": str(values.device),
                  "n_first_live_empty": cases, "joint": rows, "padded": "ok"}))
