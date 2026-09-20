"""Verify this draft bundle and optionally record an actual unittest subprocess.

Default verification is read-only; --record-checks writes only assigned Lab33 records.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / 'labs/33-kimi-k2'
READING = ROOT / 'research/reading'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def verify():
    old_k2_path = ROOT / 'research/manifests/kimi-k2-freeze.json'
    assert sha(old_k2_path) == 'e2e840e7c41ecbdd98d61c8bb573119e57d496533ee92ec79a15fbdb7dcdc2ee'
    old_k2 = read(old_k2_path)
    old_rows = old_k2['outputs'] + old_k2['reference_cache']
    old_linear_path = READING / 'kimi-linear-topic-freeze.json'
    assert sha(old_linear_path) == '506b9e2444c2fc0ba920fb76d850dc794d006a9ecdabb23b12d6ef196dc33f1d'
    old_rows += read(old_linear_path)['files']
    for row in old_rows:
        assert sha(ROOT / row['path']) == row['sha256'], row['path']
        assert (ROOT / row['path']).stat().st_size == row['bytes'], row['path']

    static = read(READING / 'kimi-k2-topic-static-check.json')
    assert static['allPassed']
    for row in static['pages']:
        assert sha(ROOT / row['path']) == row['sha256'], row['path']
    assert sum(row['mathExpressions'] for row in static['pages']) == 154
    assert sum(row['exercises'] for row in static['pages']) == 18

    final = read(LAB / 'validation/final/report.json')
    for name, expected in final['code_sha256'].items():
        assert sha(LAB / name) == expected, name
    earlier = read(LAB / 'validation/default/report.json')
    earlier.pop('code_sha256')
    comparable = dict(final)
    comparable.pop('code_sha256')
    assert earlier == comparable, 'Arithmetic changed after docstring-only correction'

    sources = read(LAB / 'sources.json')['sources']
    reference_hashes = {row['sha256'] for row in old_k2['reference_cache']}
    assert len(sources) == 4
    for source in sources:
        assert source['sha256'] in reference_hashes, source['title']
    checks_path = LAB / 'validation/checks.json'
    if checks_path.exists():
        checks = read(checks_path)
        assert checks['exit_code'] == 0 and checks['unittest_methods_passed'] == 24
        assert checks['code_sha256'] == final['code_sha256']
    return {
        'old_frozen_files_unchanged': len(old_rows),
        'source_records_matched_to_prior_cache': len(sources),
        'math_expressions': 154, 'folded_exercises': 18,
        'final_code_sha256': final['code_sha256'],
        'numeric_report_equal_to_pre_docstring_correction': True,
        'scope': 'File and record consistency only; no full-model result or website build claim.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record-checks', action='store_true')
    args = parser.parse_args()
    if args.record_checks:
        command = [sys.executable, str(LAB / 'check_examples.py')]
        process = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        output = process.stdout + process.stderr
        assert process.returncode == 0, output
        assert 'Ran 24 tests' in output and output.rstrip().endswith('OK'), output
        record = {
            'date': '2026-09-20',
            'command': '.venv/Scripts/python.exe labs/33-kimi-k2/check_examples.py',
            'exit_code': process.returncode, 'unittest_methods_passed': 24,
            'output': output,
            'scope': 'Actual CPU unittest subprocess; multiple subcases still counted as 24 methods.',
            'code_sha256': read(LAB / 'validation/final/report.json')['code_sha256'],
        }
        (LAB / 'validation/checks.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    result = verify()
    if args.record_checks:
        (READING / 'kimi-k2-topic-consistency-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
