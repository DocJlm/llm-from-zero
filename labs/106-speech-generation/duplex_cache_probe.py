"""Execute only two hash-checked Moshi cache classes on author CPU vectors."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import platform
import sys
import traceback
import typing as tp
import torch

LAB = Path(__file__).resolve().parent
ROOT = LAB.parents[1]


def identity(path):
    b = path.read_bytes()
    return {'path': str(path), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    out = Path(args.out).resolve()
    allowed = (LAB / 'results').resolve()
    if sys.flags.optimize or out == allowed or allowed not in out.parents or out.exists():
        parser.error('use normal Python and a new directory under lab/results')
    inp = LAB / 'duplex-cache-inputs-v1.json'
    data = json.loads(inp.read_text(encoding='utf-8'))
    source = ROOT / data['source']['path']
    if identity(source)['sha256'] != data['source']['sha256']:
        parser.error('fixed upstream source SHA differs')
    tree = ast.parse(source.read_text(encoding='utf-8'))
    classes = [x for x in tree.body if isinstance(x, ast.ClassDef)
               and x.name in ('KVCacheResult', 'RingKVCache')]
    if len(classes) != 2:
        parser.error('expected audited cache classes missing')
    space = {'torch': torch, 'tp': tp}
    exec(compile(ast.Module(body=classes, type_ignores=[]), str(source), 'exec'), space)
    out.mkdir(parents=True, exist_ok=False)
    (out / 'authored-inputs.json').write_bytes(inp.read_bytes())
    torch.set_num_threads(1)
    report = {'scope': data['scope'], 'python': platform.python_version(), 'torch': str(torch.__version__),
              'input': identity(inp), 'probe': identity(Path(__file__)), 'source': identity(source),
              'cases': [], 'passed': False, 'limits': data['limits']}
    failed = False
    for case in data['cases']:
        row = {'id': case['id'], 'trace': [], 'passed': False}
        try:
            cache = space['RingKVCache'](1, 1, 1, case['capacity'],
                                        respect_exec_mask=case['respect_exec_mask'],
                                        device=torch.device('cpu'), dtype=torch.float64)
            history = []
            for step in case['steps']:
                if step.get('reset_before'):
                    cache.reset(torch.tensor([True]))
                    history = []
                history.append(step['value'])
                key = torch.tensor([[[[step['value']]]]], dtype=torch.float64)
                result = cache.complete(key, key + 1000, torch.tensor([True]))
                pos = result.positions[0].tolist()
                keys = result.keys[0, 0, :, 0].tolist()
                values = result.values[0, 0, :, 0].tolist()
                row['trace'].append({'positions': pos, 'keys': keys, 'values': values,
                                     'end_offset': cache.end_offset.tolist()})
                if pos != step['expected_positions']:
                    raise AssertionError('positions differ from frozen vectors')
                visible = sorted(p for p in pos if p >= 0)
                if visible != list(range(max(0, len(history) - case['capacity']), len(history))):
                    raise AssertionError('valid position set differs from history suffix')
                for slot, p in enumerate(pos):
                    if p >= 0 and (keys[slot] != history[p] or values[slot] != history[p] + 1000):
                        raise AssertionError('physical key/value does not match reported position')
            row['passed'] = True
        except Exception:
            failed = True
            row['failure'] = traceback.format_exc()
        report['cases'].append(row)
    report['passed'] = not failed
    (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'passed': not failed, 'cases': len(report['cases']), 'out': str(out)}, ensure_ascii=False))
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
