"""Check cached v1 identities only; hashing does not certify reading."""
from pathlib import Path
import hashlib, json

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'research/manifests/testtime-primary-acquisition.json'
records = [r for r in json.loads(MANIFEST.read_text(encoding='utf-8'))['records'] if r['id'] == 'testtime-scaling-v1']
items = []
for record in records:
    items.append({k: record[k] for k in ('path', 'bytes', 'sha256')})
    for page in record.get('pages', []):
        for kind in ('text', 'image'):
            items.append(dict(page[kind], physical_page=page['physical_page'], kind=kind))
for item in items:
    data = (ROOT / item['path']).read_bytes()
    assert len(data) == item['bytes'], item['path']
    assert hashlib.sha256(data).hexdigest() == item['sha256'], item['path']
print(json.dumps({'version': '2408.03314v1', 'verified_files': len(items), 'pages': 37,
                  'manifest_sha256': hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
                  'pdf_sha256': next(r['sha256'] for r in records if r['path'].endswith('.pdf')),
                  'scope': 'Identity only; no model execution, training, numerical scan or claim of reading.'}, indent=2))
