"""Hash the new Linear teaching package; verify prior frozen research unchanged."""

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
READING = ROOT / 'research/reading'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    old_linear = json.loads((READING / 'kimi-linear-freeze.json').read_text(encoding='utf-8'))
    old_k2 = json.loads((ROOT / 'research/manifests/kimi-k2-freeze.json').read_text(encoding='utf-8'))
    old_rows = old_linear['files'] + old_k2['outputs'] + old_k2['reference_cache']
    for row in old_rows:
        assert sha(ROOT / row['path']) == row['sha256'], ('Previously frozen file changed', row['path'])

    static = json.loads((READING / 'kimi-linear-topic-static-check.json').read_text(encoding='utf-8'))
    assert static['allPassed']
    for page in static['pages']:
        assert sha(ROOT / page['path']) == page['sha256']
    assert sum(page['mathExpressions'] for page in static['pages']) == 217

    lab = ROOT / 'labs/31-kimi-linear'
    for record in [lab / 'validation/default/report.json', lab / 'validation/checks.json']:
        data = json.loads(record.read_text(encoding='utf-8'))
        for name, expected in data['code_sha256'].items():
            assert sha(lab / name) == expected, (record, name)

    paths = list((READING / 'kimi-linear-drafts').glob('*.md'))
    paths += [p for p in READING.glob('kimi-linear-topic-*') if p.is_file() and p.name != 'kimi-linear-topic-freeze.json']
    paths += [p for p in lab.rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'runs' not in p.parts]
    rows = [{'path': p.relative_to(ROOT).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(paths)]
    result = {
        'date': '2026-09-20', 'state': 'frozen_ready_for_root_review',
        'scope': 'Three drafts and Lab31; no docs/shared build/deployment.',
        'pages': static['pages'], 'exercises': 18, 'unittest_methods_passed': 24,
        'prior_frozen_files_verified': len(old_rows),
        'prior_linear_manifest_sha256': sha(READING / 'kimi-linear-freeze.json'),
        'prior_k2_manifest_sha256': sha(ROOT / 'research/manifests/kimi-k2-freeze.json'),
        'files': rows,
        'remaining': 'Root full editorial/math review, move to docs, catalog/build and browser/mobile QA.',
    }
    target = READING / 'kimi-linear-topic-freeze.json'
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        assert sha(ROOT / row['path']) == row['sha256']
    print(json.dumps({'files': len(rows), 'old_files_unchanged': len(old_rows), 'freeze_sha256': sha(target),
                      'handoff_sha256': sha(READING / 'kimi-linear-topic-handoff.md'),
                      'drafts': [{'path': p['path'], 'sha256': p['sha256']} for p in static['pages']]}, indent=2))


if __name__ == '__main__':
    main()
