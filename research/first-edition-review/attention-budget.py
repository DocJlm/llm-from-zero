"""CPU shape check of three attention paths, one FFN, and the downloadable Lab 27."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / 'docs/public/labs/transformer-basics/transformer-basics.zip'
UTIL = './docs/.vitepress/theme/utils/attention-budget.mjs'


def check_lab():
    with tempfile.TemporaryDirectory() as scratch, zipfile.ZipFile(FILE) as z:
        work = Path(scratch)
        for name in ('multihead_position.py', 'check_examples.py'):
            data = z.read('transformer-basics/labs/27-multihead-position/' + name)
            assert data == (ROOT / 'labs/27-multihead-position' / name).read_bytes()
            (work / name).write_bytes(data)
        cmd = [sys.executable, '-B', '-X', 'utf8']
        run = subprocess.run(cmd + ['multihead_position.py', '--out', 'result'],
                             cwd=work, check=True, capture_output=True)
        report = json.loads(run.stdout)
        assert report == json.loads((work / 'result/report.json').read_bytes())
        row = report['multihead']
        assert row['fused_vs_explicit_max_difference'] == 0
        assert (row['projection_parameters_without_bias'], row['score_entries']) == (64, 18)
        subprocess.run(cmd + ['check_examples.py'], cwd=work, check=True)
    return hashlib.sha256(FILE.read_bytes()).hexdigest()


def count(layers):
    return sum(p.numel() for layer in layers for p in layer.parameters())


@torch.no_grad()
def check(axis, value, row):
    h, k, v, f = {
        'heads': (value, 512 // value, 512 // value, 2048),
        'key': (8, value, 64, 2048),
        'hidden': (8, 64, 64, value)
    }[axis]
    assert (h, k, v, f) == tuple(row[key] for key in ('heads', 'key', 'val', 'hidden'))
    source, target = torch.randn(3, 512), torch.randn(4, 512)
    scores = legal = weights = 0
    for x, memory, causal in ((source, source, False), (target, target, True), (target, source, False)):
        q, key, val, out = [nn.Linear(a, b, bias=False) for a, b in
                           ((512, h*k), (512, h*k), (512, h*v), (h*v, 512))]
        size = count([q, key, val, out])
        assert size == row['projection']
        weights += size
        query = q(x).reshape(len(x), h, k).transpose(0, 1)
        keys = key(memory).reshape(len(memory), h, k).transpose(0, 1)
        values = val(memory).reshape(len(memory), h, v).transpose(0, 1)
        logits = (query @ keys.transpose(1, 2)) / k**0.5
        assert logits.shape == (h, len(x), len(memory))
        scores += logits.numel()
        if causal:
            future = torch.ones_like(logits, dtype=torch.bool).triu(1)
            logits.masked_fill_(future, -torch.inf)
        legal += torch.isfinite(logits).sum().item()
        probs = logits.softmax(dim=-1)
        if causal:
            assert not probs[future].any()
        torch.testing.assert_close(probs.sum(dim=-1), torch.ones(h, len(x)))
        joined = (probs @ values).transpose(0, 1).reshape(len(x), -1)
        result = out(joined)
        assert result.shape == x.shape and torch.isfinite(result).all()
    for x in (source, target):
        ffn = nn.Sequential(nn.Linear(512, f, bias=False), nn.ReLU(), nn.Linear(f, 512, bias=False))
        assert ffn(x).shape == x.shape and count([ffn]) == row['feedForward']
        weights += count([ffn])
    # Execute one instance of each path. Repeat the counts only, not the model.
    assert (weights*6, scores*6, legal*6) == (row['matrices'], row['scores'], row['legal'])
    return [axis, value, weights*6, scores*6, legal*6]


def main():
    torch.set_num_threads(1)
    torch.manual_seed(2017)
    js = """import { attentionBudget as budget } from '%s'
    const cases = { heads:[1,4,8,16,32], key:[16,32,64], hidden:[1024,2048,4096] }
    console.log(JSON.stringify(Object.entries(cases).flatMap(([k,vs]) =>
      vs.map(v => [k,v,budget(k,v)]))))""" % UTIL
    rows = json.loads(subprocess.check_output(['node', '--input-type=module', '-e', js], cwd=ROOT))
    assert len(rows) == 11
    with torch.device('cpu'):
        results = [check(*args) for args in rows]
    print(json.dumps({'python': sys.version.split()[0], 'torch': torch.__version__,
                      'labZip': check_lab(), 'cases': results}))


if __name__ == '__main__':
    main()
