"""Reconcile the fixed RoPE tutorial with its tests, then count two window conventions."""
from contextlib import redirect_stdout
from hashlib import sha1, sha256
from io import StringIO
import json
import math
from pathlib import Path
import sys

import torch

ROOT = Path(__file__).resolve().parents[2]
LAB43 = ROOT / "labs/43-attention-positions"
LAB44 = ROOT / "labs/44-latent-hybrid"
sys.path[:0] = [str(LAB43), str(LAB44)]
from attention_positions import rope
from hybrid import allowed_mask

UPSTREAM = ROOT / ".references/datawhalechina/llm-algo-leetcode"
MANIFEST = ROOT / "research/manifests/datawhalechina--llm-algo-leetcode.json"
FIGURES = ROOT / ".references/algo-index-figures-20261211/rendered.json"
ROPE = "02_PyTorch_Algorithms/03_RoPE_Tutorial.ipynb"
SPARSE = "01_Hardware_Math_and_Systems/25_Sparse_Computation_and_Sparse_Attention.ipynb"


def load_inputs():
    manifest = json.loads(MANIFEST.read_bytes())
    blobs = {r["path"]: r["blob_sha"] for r in manifest["files"]}
    figures = json.loads(FIGURES.read_bytes())
    assert len(figures) == 4
    notebooks, records = {}, {}
    for path in (ROPE, SPARSE):
        raw = (UPSTREAM / path).read_bytes()
        assert sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == blobs[path]
        cells = ["".join(c["source"]) for c in json.loads(raw)["cells"]]
        notebooks[path] = cells
        records[path] = dict(blob=blobs[path], sha256=sha256(raw).hexdigest())
    for figure in figures:
        path = figure["path"]
        assert figure["blob"] == blobs[path]
        raster = FIGURES.parent / (figure["name"] + ".png")
        assert sha256(raster.read_bytes()).hexdigest() == figure["render_sha256"]
        figure["referenced_in"] = [
            [path, i] for path, cells in notebooks.items()
            for i, text in enumerate(cells) if figure["name"] + ".svg" in text
        ]
    sources = [LAB43 / "attention_positions.py", LAB44 / "hybrid.py", LAB44 / "common.py"]
    labs = {f.relative_to(ROOT).as_posix(): sha256(f.read_bytes()).hexdigest() for f in sources}
    return notebooks, dict(revision=manifest["commit"], notebooks=records, figures=figures, labs=labs)


def execute(cells, path, order, space):
    with redirect_stdout(StringIO()):
        for number in order:
            exec(compile(cells[number], f"{path}#cell-{number}", "exec"), space)


def compare_pairings(cells):
    space = {}
    execute(cells, ROPE, [7, 12], space)
    adjacent = space["apply_rotary_emb"]

    def halves(q, k, factors):
        # Rearrange real/imaginary coordinates into adjacent pairs before calling the original.
        def pair(x):
            return x.unflatten(-1, (2, -1)).transpose(-1, -2).flatten(-2)
        def unpack(x):
            return x.unflatten(-1, (-1, 2)).transpose(-1, -2).flatten(-2)
        q_out, k_out = adjacent(pair(q), pair(k), factors)
        return unpack(q_out), unpack(k_out)

    rows = {}
    frequencies = space["precompute_freqs_cis"](4, 5)
    vector = torch.tensor([0., 1., 0., 0.])
    key = torch.tensor([1., 0., 0., 0.])
    for label, fn in [("adjacent", adjacent), ("halves", halves)]:
        torch.manual_seed(0)
        execute(cells, ROPE, [9], dict(space, apply_rotary_emb=fn))
        q, k = fn(vector.repeat(1, 5, 1, 1), key.repeat(1, 5, 1, 1), frequencies)
        dots = (q[0, :, 0] @ k[0, :, 0].T).tolist()
        for m, row in enumerate(dots):
            for n, value in enumerate(row):
                expected = math.sin(n - m) if label == "adjacent" else 0.
                assert abs(value - expected) < 2e-7
        rows[label] = dict(test_cell_9_passed=True, q_at_one=q[0, 1, 0].tolist(), cross_position=dots)
    assert abs(rows["adjacent"]["cross_position"][1][0] - rows["halves"]["cross_position"][1][0]) > .84
    # Two heads make swapping the time and head dimensions observable.
    torch.manual_seed(7)
    inputs = torch.randn(2, 5, 2, 4)
    rotated, _ = adjacent(inputs, inputs, frequencies)
    local = rope(inputs.transpose(1, 2), list(range(5))).transpose(1, 2)
    error = float((rotated - local).abs().max())
    assert error < 5e-7
    return dict(layouts=rows, lab43_coordinates=local.numel(), lab43_max_error=error)


def compare_masks(cells):
    space = {}
    execute(cells, SPARSE, [16], space)
    window = space["build_local_attention_mask"](8, 2)
    causal = window.tril()
    assert int(window.sum()) == 34 and int(causal.sum()) == 21
    positions = list(range(8))
    matched = allowed_mask(positions, positions, [0] * 8, window=3)
    separated = allowed_mask(positions, positions, [0] * 4 + [1] * 4, window=3)
    assert torch.equal(matched, causal[0, 0])
    lost = (matched & ~separated).nonzero().tolist()
    assert lost == [[4, 2], [4, 3], [5, 3]] and int(separated.sum()) == 18
    q = torch.zeros(1, 1, 8, 1)
    v = torch.zeros_like(q)
    v[0, 0, 1, 0] = 3.
    rows = {}
    for label, mask in [("symmetric", window), ("causal", causal)]:
        result = space["masked_attention_cpu"](q, q, v, mask).flatten().tolist()
        counts = mask[0, 0].sum(-1).tolist()
        for i, output in enumerate(result):
            expected = 3. / counts[i] if mask[0, 0, i, 1] else 0.
            assert abs(output - expected) < 1e-7
        rows[label] = dict(row_counts=counts, output=result)
    assert rows["symmetric"]["output"][0] == 1 and rows["causal"]["output"][0] == 0
    return dict(original=space["report"], variants=rows, lab44_causal=int(matched.sum()),
                lab44_two_documents=int(separated.sum()), crossing=lost)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    notebooks, result = load_inputs()
    result.update(torch=torch.__version__, device="cpu", rope=compare_pairings(notebooks[ROPE]),
                  window=compare_masks(notebooks[SPARSE]))
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(result["window"], result["rope"]["lab43_max_error"])
    print([(fig["name"], fig["referenced_in"]) for fig in result["figures"]])
