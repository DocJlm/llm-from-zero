"""Verify the two completed research packages without modifying their frozen files."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = [
    ('onpolicy-engineering', '6afff9e0a29338165088b13f3e335211b34dbef9420b351af129fb453aa1bf58',
     ['artifacts', 'sources']),
    ('distillation-independent-review', '098f1e959b01a386c47001cb9b8a9248f70ec76b764ad6bb820a324006da0fc9',
     ['products', 'collaborative_inputs', 'direct_primary_sources_and_reading_scope']),
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    dest = ROOT / 'research/reading/distillation-supplement-root-intake.json'
    if dest.exists():
        raise FileExistsError(dest)
    reviewed, staged = [], []
    for name, expected, groups in PACKAGES:
        path = ROOT / f'research/reading/{name}-freeze.json'
        assert sha(path) == expected
        obj = json.loads(path.read_text(encoding='utf8'))
        counts = {}
        for group in groups:
            for rec in obj[group]:
                actual = ROOT / rec['path']
                assert actual.stat().st_size == rec['bytes'] and sha(actual) == rec['sha256'], rec['path']
            counts[group] = len(obj[group])
        reviewed.append({'package': name, 'freeze_sha256': expected, 'identity_counts': counts})
        staged += [r['path'] for r in obj[groups[0]]] + [path.relative_to(ROOT).as_posix()]
    run = subprocess.run([sys.executable, '-B', '-X', 'utf8',
                          str(ROOT / 'research/distillation-independent-review-check.py')],
                         cwd=ROOT, check=True, text=True, encoding='utf8', capture_output=True)
    result = json.loads(run.stdout)
    assert result['passed'] and result['checks'] == 89
    out = {'schema': 'distillation-supplement-root-intake-v1', 'date': '2026-09-20',
           'packages': reviewed, 'independent_math_reexecution': result,
           'scope': 'SHA identity verification plus reexecution of an independently authored mathematical check; not new training or full rereading of all primary sources',
           'root_reading_record': 'research/reading/distillation-supplement-root-review.md',
           'explicit_backup_paths': staged, 'script_sha256': sha(Path(__file__))}
    with dest.open('x', encoding='utf8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps({'passed': True, 'packages': reviewed, 'checks': result['checks'],
                      'backup_paths': len(staged)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
