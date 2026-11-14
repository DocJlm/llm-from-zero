"""Execute selected pinned cookbook functions on CPU. No service, benchmark dataset or model."""
import ast
from hashlib import sha256
import json
from pathlib import Path
from typing import List

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def functions(source, indices, names):
    cells = json.loads(source)['cells']
    ns = {'torch': torch, 'np': np, 'List': List}
    for i in indices:
        tree = ast.parse(''.join(cells[i]['source']))
        tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
        exec(compile(tree, f'fixed-cookbook-cell-{i}', 'exec'), ns)
    assert names <= ns.keys()
    return ns


def main():
    manifest = json.loads((HERE.parent/'manifests/codestral-embed-20261114.json').read_bytes())
    sources = {}
    for row in manifest['files']:
        if row['file'].endswith('.ipynb'):
            b = (ROOT/manifest['snapshot']/row['file']).read_bytes()
            assert sha256(b).hexdigest() == row['sha256']
            sources[row['file']] = b
    names = {'quantize_'+fmt for fmt in ('int8','uint8','int4','uint4','binary','ubinary')}
    names.update({'_pack_sign_bits','_unpack_sign_bits','_unpack_nibbles','dequantize'})
    ns = functions(sources['dequantization.ipynb'], [9,12,15,18,21,25], names)
    results = []
    for values in ([-1.,0.,.25,-.5,1.,.75,0.,-1.,.5], [0.]*9, [.375]):
        x = torch.tensor(values, dtype=torch.float32, device='cpu')
        for fmt in ('int8','uint8','int4','uint4','binary','ubinary'):
            raw = ns['quantize_'+fmt](x)
            q, scale = raw if isinstance(raw, tuple) else (raw, 1.)
            out = ns['dequantize'](q, fmt, orig_dim=len(x), scale=scale)
            assert len(out) == len(x) and torch.isfinite(out).all()
            factor = 8 if fmt.endswith('binary') else 2 if fmt.endswith('4') else 1
            assert q.numel()*q.element_size() == (len(x)+factor-1)//factor
            if fmt.endswith('binary'):
                as_string = ''.join('1' if v>0 else '0' for v in values)
                padded = as_string.ljust(8*len(q), '0')
                expected = [int(padded[i:i+8],2) - (128 if fmt=='binary' else 0) for i in range(0,len(padded),8)]
                assert q.tolist() == expected and out.tolist() == [1. if v>0 else -1. for v in values]
            else:
                step = {'int8':1/127, 'uint8':1/127.5, 'int4':scale/7, 'uint4':scale/7.5}[fmt]
                assert (out-x).abs().max().item() <= step/2 + 1e-7
            results.append(dict(input=values, format=fmt, stored=q.tolist(), restored=out.tolist(), scale=scale))
    recall = functions(sources['code_embedding.ipynb'],[14],{'evaluate_recall_at_k'})['evaluate_recall_at_k']
    evidence = json.loads((HERE/'cpu-results.json').read_bytes())
    data = json.loads((ROOT/'labs/173-code-file-retrieval/fixtures.json').read_bytes())
    targets = {q['id']:q['relevant'] for q in data['queries']}
    for r in evidence['results']:
        assert recall(r['files'], targets[r['query']], r['k']) == r['recall']
    assert recall(['amount.py'], [], 1) == 0
    report = dict(cookbook_commit=manifest['cookbook_commit'], torch=torch.__version__, numpy=np.__version__,
                  scope='Original selected CPU functions; artificial values and file ranking; no network or model.',
                  format_cases=results, recall_rows=evidence['cases'], empty_reference_recall=0)
    (HERE/'notebook-results.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('18 original quantization and dequantization pairs; 36 original file recall calculations and empty reference checked.')


if __name__ == '__main__':
    main()
