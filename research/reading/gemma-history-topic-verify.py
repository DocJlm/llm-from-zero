"""Read-only consistency verification, or record fresh Lab36 checks with --record-checks."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
READING = ROOT / 'research/reading'
LAB = ROOT / 'labs/36-gemma-history'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def verify():
    for row in read(LAB / 'sources.json')['sources']:
        assert sha(ROOT / row['cache']) == row['sha256'], row['cache']
    previous = [
        ('research/manifests/kimi-k2-freeze.json', 'e2e840e7c41ecbdd98d61c8bb573119e57d496533ee92ec79a15fbdb7dcdc2ee', ['outputs', 'reference_cache']),
        ('research/reading/kimi-linear-topic-freeze.json', '506b9e2444c2fc0ba920fb76d850dc794d006a9ecdabb23b12d6ef196dc33f1d', ['files']),
        ('research/reading/kimi-k2-topic-freeze.json', 'a92a8b0552dc2635bf53685b394fa750eb1c0f867dc458da6a535d26746f9405', ['files']),
        ('research/reading/kimi-k3-topic-freeze.json', 'bf187fe874e2a9c4c24d99f01f39ee77b5a318a438bfca83b84b0a38cdea60f0', ['files']),
    ]
    old_count = 0
    for relative, expected, keys in previous:
        assert sha(ROOT / relative) == expected, relative
        manifest = read(ROOT / relative)
        for key in keys:
            for row in manifest[key]:
                assert sha(ROOT / row['path']) == row['sha256'], row['path']
                old_count += 1
    static = read(READING / 'gemma-history-topic-static-check.json')
    assert static['allPassed']
    for row in static['pages']:
        assert sha(ROOT / row['path']) == row['sha256'], row['path']
    report = read(LAB / 'results/reference-cpu/results.json')
    for name, expected in report['code_sha256'].items():
        assert sha(LAB / name) == expected, name
    checks = read(LAB / 'validation/checks.json')
    assert checks['exit_code'] == 0 and checks['unittest_methods_passed'] == 28
    for name, expected in checks['code_sha256'].items():
        assert sha(LAB / name) == expected, name
    assert checks['existing_output_refusal']['exit_code'] != 0
    assert checks['existing_output_refusal']['saved_result_unchanged']
    current_freeze = READING / 'gemma-history-topic-freeze.json'
    if current_freeze.exists():
        for row in read(current_freeze)['files']:
            assert sha(ROOT / row['path']) == row['sha256'], row['path']
            assert (ROOT / row['path']).stat().st_size == row['bytes'], row['path']
    return {'old_frozen_paths_unchanged': old_count,
            'source_sha_checked': len(read(LAB / 'sources.json')['sources']),
            'math_expressions': sum(p['mathExpressions'] for p in static['pages']),
            'folded_answers': sum(p['exercises'] for p in static['pages']),
            'unittest_methods_passed': 28,
            'code_sha256': checks['code_sha256'],
            'root_notes_sha256': {name: sha(READING / name) for name in ['gemma1-primary.md', 'gemma2-primary.md', 'gemma3-primary.md', 'gemma-history-pytorch-primary.md']},
            'scope': 'Hash/record verification; no additional paper full-read claims or website QA.'}


def record_checks():
    destination = LAB / 'validation'
    destination.mkdir(exist_ok=True)
    for name in ['checks.json', 'checks.txt']:
        if (destination / name).exists():
            raise FileExistsError(f'Refusing to replace {destination / name}')
    command = [sys.executable, '-X', 'utf8', str(LAB / 'check_examples.py')]
    run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    log = run.stdout + run.stderr
    count = re.search(r'Ran (\d+) tests', log)
    saved = LAB / 'results/reference-cpu/results.json'
    before = sha(saved)
    refused = subprocess.run([sys.executable, '-X', 'utf8', str(LAB / 'run_lab.py'), '--out', str(saved.parent)], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    record = {'command': command, 'exit_code': run.returncode, 'unittest_methods_passed': int(count[1]) if count else None,
              'code_sha256': {name: sha(LAB / name) for name in ['gemma_arithmetic.py', 'run_lab.py', 'check_examples.py']},
              'existing_output_refusal': {'exit_code': refused.returncode, 'message': refused.stderr, 'saved_result_unchanged': before == sha(saved)}}
    (destination / 'checks.txt').write_text(log, encoding='utf-8')
    (destination / 'checks.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    assert run.returncode == 0, log


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record-checks', action='store_true')
    args = parser.parse_args()
    if args.record_checks:
        record_checks()
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
