"""Verify frozen identities and independently rerun the finite-space script."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / 'research/reading/rl-foundations-primary-freeze.json'
EXPECTED = '066e9debe8a3d99de87ffcce2d43e24978429d42e0d65262bfecca2b7b777cf0'


def main():
    assert hashlib.sha256(FREEZE.read_bytes()).hexdigest() == EXPECTED
    package = json.loads(FREEZE.read_bytes())
    for key in ('products', 'cached_sources'):
        for item in package[key]:
            raw = (ROOT / item['path']).read_bytes()
            assert len(raw) == item['bytes'], item['path']
            assert hashlib.sha256(raw).hexdigest() == item['sha256'], item['path']
    completed = subprocess.run(
        [sys.executable, '-B', '-X', 'utf8', str(ROOT / 'research/rl-foundations-primary-arithmetic.py')],
        cwd=ROOT, check=True, capture_output=True, encoding='utf-8')
    rerun = json.loads(completed.stdout)
    saved = json.loads((ROOT / 'research/reading/rl-foundations-primary-arithmetic.json').read_bytes())
    assert rerun == saved, 'Rerun differs from frozen arithmetic report'
    result = {
        'status': 'passed', 'freeze_sha256': EXPECTED,
        'products_verified': len(package['products']),
        'cached_sources_verified': len(package['cached_sources']),
        'rerun_exact_json_equal': True, 'arithmetic_checks': rerun['count'],
        'finite_difference_coordinates': rerun['finite_difference_coordinates'],
        'reading_scope': 'Separate root review; hash matching is not full-paper reading',
        'upstream_training_run': False,
    }
    target = ROOT / 'research/reading/rl-foundations-root-intake.json'
    with target.open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
