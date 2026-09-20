"""Freeze the completed Model Soups reading, without rewriting acquisition history."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/reading/merging-primary-freeze.json'

def identity(path):
    raw = (ROOT / path).read_bytes()
    return {'path': path, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def check(row):
    actual = identity(row['path'])
    assert actual == {k: row[k] for k in actual}, row['path']

if '--verify' in sys.argv:
    result = json.loads(OUT.read_text(encoding='utf8'))
else:
    products = [
        'research/merging-primary-acquire.py',
        'research/merging-primary-source-probe.py',
        'research/merging-primary-source-probe-before-crlf-fix.py',
        'research/merging-primary-freeze.py',
        'research/manifests/merging-primary-model-soups-v3.json',
        'research/manifests/merging-primary-source.json',
        'research/reading/merging-primary-model-soups-root.md',
        'research/reading/merging-primary-code-root.md',
        'research/reading/merging-primary-source-probe.json',
        'research/reading/merging-primary-handoff.md',
    ]
    acquisition = json.loads((ROOT / products[4]).read_text(encoding='utf8'))
    code = json.loads((ROOT / products[5]).read_text(encoding='utf8'))
    sources = list(acquisition['sources'].values())
    for page in acquisition['pages']:
        sources.extend([page['text'], page['image']])
    sources.extend({k: row[k] for k in ('path', 'bytes', 'sha256')} for row in code['sources'])
    assert len(sources) == 87 and len({r['path'] for r in sources}) == 87
    result = {
        'schema': 'model-soups-root-research-freeze-v1',
        'status': 'primary_reading_complete_not_chapter_or_model_quality_reproduction',
        'paper_version': '2203.05482v3',
        'code_commit': 'd5398f181ea51c5cd9d95ebacc6ea7132bb108ec',
        'actual_reading': {'paper_text_pages': 34, 'paper_png_pages': [1, *range(3, 9), *range(15, 35)],
                           'source_files_full': 13, 'source_lines_full': 1514, 'structured_data_files': 4},
        'products': [identity(p) for p in products], 'sources': sources,
        'limits': ['No upstream training or full model inference', 'No weight or dataset download',
                   'Identity verification is distinct from actual reading',
                   'No TIES/DARE or all cited literature reading claim'],
    }
for group in ('products', 'sources'):
    for row in result[group]:
        check(row)
if '--verify' not in sys.argv:
    with OUT.open('x', encoding='utf8', newline='\n') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
print(json.dumps({'all_exact': True, 'products': len(result['products']), 'sources': len(result['sources']),
                  'freeze': identity(OUT.relative_to(ROOT).as_posix())}, ensure_ascii=False))
