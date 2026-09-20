"""Freeze final author package; verify historical manifests with one explicit doc map."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/reading/testtime-course-freeze.json'
DESIGN = ROOT / 'research/reading/testtime-course-design-freeze.json'
NUMERIC = ROOT / 'research/reading/testtime-course-numerical-freeze.json'
MAPPING = {'labs/64-test-time-selection/README.md': 'labs/64-test-time-selection/archived-docs/formal-v1-README.md'}


def row(path):
    raw = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def historical():
    counts = {}
    for manifest, expected, mapping in [
        (DESIGN, 'c08a7e0c3e095469a4b16cea5da4623b6714642f54a686472bb025ae65393107', {}),
        (NUMERIC, '1aa7f09d62ffe1fca5a45f9e1c72acaf733c7e06d4bc36a6e3f09268657beeaf', MAPPING),
    ]:
        if row(manifest)['sha256'] != expected:
            raise ValueError('Historical manifest changed')
        data = json.loads(manifest.read_text(encoding='utf-8'))
        for old in data['products']:
            actual = row(ROOT / mapping.get(old['path'], old['path']))
            if (actual['bytes'], actual['sha256']) != (old['bytes'], old['sha256']):
                raise ValueError('Historical mismatch: ' + old['path'])
        counts[manifest.name] = len(data['products'])
    archive = (ROOT / MAPPING['labs/64-test-time-selection/README.md']).read_bytes()
    before = '也不读取/执行报告目录里的Python源码'.encode()
    after = '也不导入/执行报告目录里的Python源码（会读取其字节以核对身份）'.encode()
    if archive.count(before) != 1 or archive.replace(before, after) != (ROOT / 'labs/64-test-time-selection/README.md').read_bytes():
        raise ValueError('README repair differs from one approved phrase')
    return counts


counts = historical()
if '--verify' in sys.argv:
    data = json.loads(OUT.read_text(encoding='utf-8'))
    if data['historical_path_mapping'] != MAPPING:
        raise ValueError('Historical map differs')
    for item in data['products']:
        if row(ROOT / item['path']) != item:
            raise ValueError(item['path'])
    for source in data['sources']:
        if row(ROOT / source['path']) != {k: source[k] for k in ['path', 'bytes', 'sha256']}:
            raise ValueError(source['path'])
    print(json.dumps({'verified_products': len(data['products']), 'verified_sources': len(data['sources']),
                      'historical': counts, 'mapped_documents': 1, 'manifest_sha256': row(OUT)['sha256'],
                      'model_runs': 0, 'snippet_execs': 0, 'report_replays': 0}))
else:
    if OUT.exists():
        raise FileExistsError(OUT)
    files = [
        'research/reading/testtime-course-1110.md',
        'research/reading/testtime-course-before-final-review.md',
        'research/reading/testtime-course-author-review.md',
        'research/reading/testtime-course-handoff.md',
        'research/reading/testtime-course-chapter-source-scope.json',
        'research/testtime-course-chapter-check.py',
        'research/testtime-course-chapter-check-v2.py',
        'research/reading/testtime-course-chapter-check-v1.json',
        'research/reading/testtime-course-chapter-check-v2.json',
        'research/testtime-course-chapter-binding.py',
        'research/reading/testtime-course-chapter-binding.json',
        'research/testtime-course-chapter-binding-v2.py',
        'research/reading/testtime-course-chapter-binding-v2.json',
        'research/testtime-course-math-check.mjs',
        'research/testtime-course-math-final.mjs',
        'research/reading/testtime-course-math-check-v1.json',
        'research/reading/testtime-course-math-check-v2.json',
        'research/reading/testtime-course-math-check-v3.json',
        'research/reading/testtime-course-math-check-v4.json',
        'research/reading/testtime-course-math-check-v5-error.json',
        'research/reading/testtime-course-math-check-v6.json',
        'research/testtime-course-freeze.py',
        'research/reading/testtime-course-design-freeze.json',
        'research/reading/testtime-course-numerical-freeze.json',
        'labs/64-test-time-selection/README.md',
        'labs/64-test-time-selection/archived-docs/formal-v1-README.md',
    ]
    sources = json.loads((ROOT / 'research/reading/testtime-course-chapter-source-scope.json').read_text(encoding='utf-8'))['sources']
    data = {'status': 'complete author candidate; independent/site acceptance belongs to root',
            'products': [row(ROOT / path) for path in files], 'sources': sources,
            'historical_path_mapping': MAPPING, 'historical_verified': counts,
            'verification_scope': 'Byte identities only; no execution from snapshot or report directory.'}
    with OUT.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'products': len(files), 'sources': len(sources), 'historical': counts,
                      'sha256': row(OUT)['sha256']}))
