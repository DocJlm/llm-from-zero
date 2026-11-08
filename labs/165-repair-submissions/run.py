"""Execute the book's original repair fixtures, then compare patch selection rules."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def source(case, expression):
    return f"def solve({case['args']}):\n    return {expression}\n"


def choose(attempts):
    """Selection sees action and diff only. Hidden test outcomes are unavailable."""
    consumed, latest = [], None
    for number, signals in enumerate(attempts, 1):
        consumed.append(number)
        if signals['nonempty']:
            latest = number
            if signals['action'] == 'finish':
                break
    return consumed, latest


def test_module(path, tests):
    solve = runpy.run_path(str(path))['solve']
    result = []
    for group, examples in tests.items():
        for inputs, expected in examples:
            actual = solve(*inputs)
            result.append({'suite': group, 'inputs': inputs, 'expected': expected,
                           'actual': actual, 'pass': type(actual) is type(expected) and actual == expected})
    return result


def check_candidate(path, code, tests):
    path.write_bytes(code.encode())
    result = subprocess.run([sys.executable, '-I', '-B', str(HERE/'run.py'), '--probe'],
                            cwd=path.parent, input=json.dumps(tests).encode(),
                            stdout=subprocess.PIPE, check=True, timeout=15)
    return json.loads(result.stdout)


def evaluate(case, path):
    tests = {k: case[k] for k in ('visible', 'hidden')}
    original = source(case, case['baseline'])
    before = check_candidate(path, original, tests)
    assert all(t['pass'] for t in before if t['suite'] == 'visible')
    assert any(not t['pass'] for t in before if t['suite'] == 'hidden')
    rows, signals = [], []
    for number, (expression, action) in enumerate(case['attempts'], 1):
        code = original if expression is None else source(case, expression)
        diff = ''.join(difflib.unified_diff(original.splitlines(True), code.splitlines(True),
                                           fromfile='a/task.py', tofile='b/task.py'))
        signals.append({'action': action, 'nonempty': bool(diff.strip())})
        checked = check_candidate(path, code, tests)
        rows.append({'number': number, **signals[-1], 'diff': diff, 'tests': checked,
                     'resolved': bool(diff) and all(t['pass'] for t in checked)})
    consumed, submit = choose(signals)
    return {'issue': case['key'], 'baseline': before, 'attempts': rows, 'consumed': consumed,
            'submitted': submit, 'first_resolved': rows[0]['resolved'],
            'delivered_resolved': submit is not None and rows[submit-1]['resolved'],
            'any_in_consumed': any(rows[i-1]['resolved'] for i in consumed),
            'any_of_three': any(r['resolved'] for r in rows)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path)
    parser.add_argument('--probe', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(test_module(Path('task.py'), json.load(sys.stdin))))
        return
    if args.out is None:
        parser.error('use --out FILE')
    fixture = (HERE/'cases.json').read_text(encoding='utf8').encode('utf8')
    cases = json.loads(fixture)
    assert len({c['key'] for c in cases}) == len(cases)
    with tempfile.TemporaryDirectory(prefix='repair-exercise-') as folder:
        rows = [evaluate(c, Path(folder)/'task.py') for c in cases]
    report = {'fixture_sha256': hashlib.sha256(fixture).hexdigest(), 'issues': len(rows),
              'candidate_runs': sum(len(r['attempts']) for r in rows),
              'selected_protocol_runs': sum(len(r['consumed']) for r in rows),
              'counts': {metric: sum(r[metric] for r in rows) for metric in
                         ('first_resolved','delivered_resolved','any_in_consumed','any_of_three')},
              'rows': rows}
    raw = (json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=args.out.parent, delete=False) as handle:
        handle.write(raw)
        temp = Path(handle.name)
    temp.replace(args.out)
    print(json.dumps({k:v for k,v in report.items() if k!='rows'},ensure_ascii=False))


if __name__ == '__main__':
    main()
