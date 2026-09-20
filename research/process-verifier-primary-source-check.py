"""Read-only cache identity audit; hashing is not a reading claim."""
from pathlib import Path
import hashlib, json
ROOT = Path(__file__).resolve().parents[1]
manifest = ROOT / 'research/manifests/testtime-primary-acquisition.json'
records = [r for r in json.loads(manifest.read_text(encoding='utf-8'))['records']
           if r['id'] == 'verify-step-by-step-v1']
rows = []
for record in records:
    rows.append({k: record[k] for k in ('path', 'bytes', 'sha256')})
    for page in record.get('pages', []):
        rows.extend(page[k] for k in ('text', 'image'))
for row in rows:
    data = (ROOT / row['path']).read_bytes()
    assert len(data) == row['bytes'], row['path']
    assert hashlib.sha256(data).hexdigest() == row['sha256'], row['path']
assert len(rows) == 60
pdf = next(r for r in records if r['path'].endswith('.pdf'))
assert pdf['sha256'] == 'fbd170e2042c32950c3fe97d3a558d89e8a8dffaadc942e774ccb4b751abc123'
print(json.dumps({'version': '2305.20050v1', 'verified_files': len(rows), 'pages': pdf['page_count'],
                  'pdf_sha256': pdf['sha256'], 'manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest(),
                  'scope': 'SHA/size identities only; 0 upstream program/model execution.'}, indent=2))
