"""Audit the 66 Part III tasks, receipts and small Git blobs without extracting archives."""
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREFIX = 'part03-goals-20261229'
REVISION = '639940d211404231535c3eb7b65cc450caa0b8c6'
NODE = 'node --test --test-reporter=spec tests/record-pairing.test.mjs tests/math-rendering.test.mjs tests/math-lean.test.mjs tests/mermaid-fence.test.mjs'.split()


def read(label):
    return json.loads((HERE / (PREFIX + '-' + label + '.json')).read_bytes())


def check_ledger(source, inputs):
    table = []
    for line in source.splitlines():
        if not line.startswith('| ['):
            continue
        item, goal, task, answer = line[2:-2].split(' | ')
        assert len(task) >= 9 and len(answer) >= 18, item
        table.append((item, goal))
    for link in re.findall(r'\]\(([^)]+)\)', source):
        assert link.startswith('https://') or (HERE / link).is_file(), link
    catalog = json.loads((ROOT / 'docs/.vitepress/theme/data/catalog.json').read_bytes())
    ordered = sorted((c for c in catalog if c['kind'] == 'course' and 300 < c['order'] < 400),
                     key=lambda c: c['order'])
    assert [c['order'] for c in ordered] == list(range(301, 315))
    expected = []
    for page in ordered:
        path = 'docs/zh-cn/' + page['slug'] + '.md'
        assert path in inputs
        raw = (ROOT / path).read_text('utf8')
        goals = raw.split('goals:\n')[1].split('\nsources:')[0].splitlines()
        assert goals == ['  - ' + g for g in page['goals']], path
        for number, goal in enumerate(page['goals'], 1):
            expected.append((f"[{page['order']}.{number}](../../{path})", goal))
    assert table == expected and len(table) == 66


def check_git(names):
    entries = sorted(names)
    request = ''.join(REVISION + ':' + name + '\n' for name in entries).encode()
    result = subprocess.check_output(['git', 'cat-file', '--batch'], input=request, cwd=ROOT)
    for name in entries:
        header, result = result.split(b'\n', 1)
        oid, kind, count = header.split()
        assert kind == b'blob'
        end = int(count)
        assert result[:end] == (ROOT / name).read_bytes() and result[end:end+1] == b'\n', name
        result = result[end+1:]
    assert not result


def check_inputs(site, examples, labs):
    names = set()
    for evidence in [site, examples]:
        for name, checksum in evidence['inputs'].items():
            assert sha256((ROOT / name).read_bytes()).hexdigest() == checksum, name
            names.add(name)
    for path in HERE.glob(PREFIX + '-*'):
        if path.resolve() != Path(__file__).resolve() and path.suffix in {'.js', '.json', '.py'}:
            names.add(path.relative_to(ROOT).as_posix())
    check_git(names | {'tests/record-pairing.test.mjs'})
    for pack in labs['packages']:
        path = pack['file']
        data = subprocess.check_output(['git', 'show', 'HEAD:' + path], cwd=ROOT)
        assert sha256(data).hexdigest() == pack['sha256'] and len(data) == pack['bytes']
        assert data == subprocess.check_output(['git', 'show', REVISION + ':' + path], cwd=ROOT)
        if (ROOT / path).exists():
            assert data == (ROOT / path).read_bytes()


def check_numbers(examples, labs, backward):
    assert examples['numpy'] == labs['numpy'] == '2.5.2'
    assert examples['python'] == labs['python'] == '3.13.7'
    rows = examples['pages']
    assert [r['order'] for r in rows] == list(range(301, 315))
    assert sum(r['runs'] for r in rows) == 73 and sum(r['matches'] for r in rows) == 12
    assert all(len(r['outputs']) == r['runs'] for r in rows)
    assert examples['basic']['losses'] == [0.299001, 0.949674, 0.299001]
    assert [r['sumSquares'] for r in examples['basic']['pairing']] == [42, 2, 2, 42, 10, 2]
    assert examples['regression']['table'][1].endswith('0.1625 18.2125')
    assert [r[2:] for r in examples['evaluation']['waiting']] == [[398, 0], [400, 2], [400, 80]]
    assert round(examples['evaluation']['testMSE'], 6) == 0.046560
    assert backward['device'] == 'cpu' and backward['dtype'] == 'torch.float64'
    assert backward['sumGradient'] == [2, 0] and backward['meanGradient'] == [1, 0]
    assert backward['wrongDirection'] == [-2, -4]
    assert len(backward['central']) == 3 and all(abs(x-2)+abs(y) < 1e-9 for _, x, y in backward['central'])
    assert [p['members'] for p in labs['packages']] == [30, 8]
    commands = labs['commands']
    assert len(commands) == 20 and all(r['stdoutMatched'] for r in commands)
    assert sum(r['tests'] for r in commands) == 108 and labs['splits'] == 70
    assert len(labs['invalid']) == 3 and labs['posterior']['cases'] == 93
    assert len(labs['fits']) == len(labs['projections']) == 3 and labs['kkt']['multiplier'] == '5/2'
    assert len(labs['classifiers']) == 2
    for row in labs['classifiers']:
        assert row['next_step'] == [37, 38] and row['next_parameter_max_error'] < 1e-12
        assert row['finite_difference_max_error'] < 1e-8 and row['probability_max_error'] < 1e-12


def check_site(site, labs):
    assert site['fixtureOnly'] and site['released'] and not site['errors'] and not site['uploaded']
    sizes = {p['file'].split('public/')[1]: p['bytes'] for p in labs['packages']}
    assert len(site['visits']) == 56 and len(site['states']) == 40
    for w in [320, 1280]:
        assert len({src for width, src in site['images'] if width == w}) == 9
        assert sum(width == w and sizes[path] == size for width, _, path, size in site['links']) == 12
        for px in [17, 22]:
            assert {k for a, b, k, x in site['visits'] if (a, b) == (w, px) and x <= 1} == set(range(301,315))
            states = [r[2:] for r in site['states'] if r[:2] == [w, px]]
            assert [r[3] for r in states if r[0] == 302] == [42, 2, 2, 42, 10, 2]
            assert [r[1:] for r in states if r[0] == 303] == [[135, 1, 4], [0, 2.5, 2.5], [45, 4, 1]]
            graph, = [r for r in states if r[0] == 308]
            assert graph[1] == 5 and graph[2] == graph[3] and graph[4] == 0
            if w == 320:
                assert graph[2] > 0


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    site, examples, labs, backward = map(read, ('site', 'examples', 'labs', 'backward'))
    check_ledger((HERE / (PREFIX + '.md')).read_text('utf8'), site['inputs'].keys() & examples['inputs'].keys())
    check_inputs(site, examples, labs)
    check_numbers(examples, labs, backward)
    check_site(site, labs)
    if '--node' in sys.argv:
        subprocess.run(NODE, cwd=ROOT, check=True)
    print('14 lessons, 66 goals, 73 snippets, 108 lab tests, 56 page checks, 40 states, 24 downloads')
