"""Freeze this bounded paper-reading package; no model or numerical experiment."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'research/reading/testtime-scaling-freeze.json'
ACQ = 'research/manifests/testtime-primary-acquisition.json'
PRODUCTS = [
    *[f'research/reading/testtime-scaling-stage-{i}.md' for i in range(1, 6)],
    'research/reading/testtime-scaling-notes.md',
    'research/reading/testtime-scaling-code-entries.md',
    'research/reading/testtime-scaling-source-check-results.json',
    'research/reading/testtime-scaling-handoff.md',
    'research/testtime-scaling-source-check.py',
    'research/testtime-scaling-freeze.py',
]

def identity(path):
    data = (ROOT / path).read_bytes()
    return {'path': path, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}

def original_sources():
    records = [r for r in json.loads((ROOT / ACQ).read_text(encoding='utf-8'))['records']
               if r['id'] == 'testtime-scaling-v1']
    rows = []
    for r in records:
        rows.append({k: r[k] for k in ('path', 'bytes', 'sha256')})
        for page in r.get('pages', []):
            rows.extend(page[k] for k in ('text', 'image'))
    assert len(rows) == 76
    for row in rows:
        assert identity(row['path']) == row, row['path']
    return rows

def verify(frozen):
    for group in ('products', 'sources'):
        for row in frozen[group]:
            assert identity(row['path']) == row, row['path']
    original_sources()
    return {'status': 'pass', 'products': len(frozen['products']),
            'sources': len(frozen['sources']), 'original_source_files': 76,
            'actual_reading_pages': 37, 'figures_read': 29,
            'model_runs': 0, 'numerical_scans': 0}

if sys.argv[1:] == ['--verify']:
    obj = json.loads(DEST.read_text(encoding='utf-8'))
    result = verify(obj)
elif not sys.argv[1:]:
    if DEST.exists():
        raise FileExistsError(f'Refuse overwriting existing freeze: {DEST}')
    source_rows = original_sources() + [identity(ACQ)] + [identity(
        f'.references/testtime-primary/testtime-scaling-v1/detail-{i}.png') for i in (36, 37)]
    obj = {'schema': 'testtime-scaling-reading-freeze-v1',
           'created_utc': datetime.now(timezone.utc).isoformat(),
           'paper_version': '2408.03314v1',
           'scope': '37 complete TXT+PNG pages; all 29 figures and appendices A-M. '
                    'Web entry identification only; no code implementation reading, model run or numerical scan.',
           'products': [identity(p) for p in PRODUCTS], 'sources': source_rows}
    result = verify(obj)
    DEST.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
else:
    raise SystemExit('Usage: testtime-scaling-freeze.py [--verify]')
result['freeze_sha256'] = hashlib.sha256(DEST.read_bytes()).hexdigest()
print(json.dumps(result, ensure_ascii=False, indent=2))
