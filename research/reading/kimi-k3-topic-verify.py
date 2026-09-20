"""Read-only consistency verification, or record actual Lab35 tests with --record-checks."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
READING = ROOT / 'research/reading'
LAB = ROOT / 'labs/35-kimi-k3'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def verify():
    frozen = [
        ('research/manifests/kimi-k2-freeze.json', 'e2e840e7c41ecbdd98d61c8bb573119e57d496533ee92ec79a15fbdb7dcdc2ee', ['outputs', 'reference_cache']),
        ('research/reading/kimi-linear-topic-freeze.json', '506b9e2444c2fc0ba920fb76d850dc794d006a9ecdabb23b12d6ef196dc33f1d', ['files']),
        ('research/reading/kimi-k2-topic-freeze.json', 'a92a8b0552dc2635bf53685b394fa750eb1c0f867dc458da6a535d26746f9405', ['files']),
    ]
    old = []
    for relative, expected, keys in frozen:
        assert sha(ROOT / relative) == expected, relative
        manifest = read(ROOT / relative)
        for key in keys:
            old += manifest[key]
    for row in old:
        assert sha(ROOT / row['path']) == row['sha256'], row['path']
        assert (ROOT / row['path']).stat().st_size == row['bytes'], row['path']
    source_rows = read(LAB / 'sources.json')['sources']
    for row in source_rows:
        assert sha(ROOT / row['cache']) == row['sha256'], row['cache']
    fixed_hf = read(ROOT / 'research/manifests/kimi-k3-hf-source.json')['files']
    for row in fixed_hf:
        assert sha(ROOT / row['cache']) == row['sha256'], row['cache']
    static = read(READING / 'kimi-k3-topic-static-check.json')
    assert static['allPassed']
    for row in static['pages']:
        assert sha(ROOT / row['path']) == row['sha256'], row['path']
    assert sum(row['mathExpressions'] for row in static['pages']) == 134
    assert sum(row['exercises'] for row in static['pages']) == 18
    report = read(LAB / 'validation/default/report.json')
    for name, expected in report['code_sha256'].items():
        assert sha(LAB / name) == expected, name
    checks = LAB / 'validation/checks.json'
    if checks.exists():
        check_data = read(checks)
        assert check_data['exit_code'] == 0 and check_data['unittest_methods_passed'] == 24
        assert check_data['code_sha256'] == report['code_sha256']
        assert check_data['existing_output_refusal']['exit_code'] != 0
        assert check_data['existing_output_refusal']['saved_report_unchanged']
    return {
        'old_frozen_paths_unchanged': len(old),
        'direct_source_sha_checked': len(source_rows),
        'selected_HF_source_sha_checked': len(fixed_hf),
        'math_expressions': 134, 'folded_answers': 18,
        'code_sha256': report['code_sha256'],
        'root_notes_current_sha256': {name: sha(READING / name) for name in ['kimi-k3-primary.md', 'kimi-k3-hf-primary.md', 'attention-residuals-primary.md']},
        'scope': 'SHA/record consistency, not extra source reading or rendered site QA.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record-checks', action='store_true')
    args = parser.parse_args()
    if args.record_checks:
        process = subprocess.run([sys.executable, '-X', 'utf8', str(LAB / 'check_examples.py')], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        output = process.stdout + process.stderr
        assert process.returncode == 0 and 'Ran 24 tests' in output and output.rstrip().endswith('OK'), output
        saved_report = LAB / 'validation/default/report.json'
        saved_hash = sha(saved_report)
        refusal = subprocess.run([sys.executable, '-X', 'utf8', str(LAB / 'run_lab.py'), '--out', str(saved_report.parent)], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        assert refusal.returncode != 0 and 'FileExistsError' in refusal.stderr, refusal.stderr
        assert sha(saved_report) == saved_hash
        record = {'date': '2026-09-20', 'command': '.venv/Scripts/python.exe -X utf8 labs/35-kimi-k3/check_examples.py',
                  'exit_code': process.returncode, 'unittest_methods_passed': 24, 'output': output,
                  'code_sha256': read(LAB / 'validation/default/report.json')['code_sha256'],
                  'existing_output_refusal': {'exit_code': refusal.returncode, 'exception': 'FileExistsError', 'saved_report_unchanged': True, 'saved_report_sha256': saved_hash},
                  'scope': 'Actual CPU execution of independent scalar/closed-form checks, not full-model validation.'}
        (LAB / 'validation/checks.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    result = verify()
    if args.record_checks:
        (READING / 'kimi-k3-topic-consistency-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
