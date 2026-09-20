"""Pin three verified historical report versions; downloads are not reading."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import runpy

ROOT = Path(__file__).resolve().parents[1]
helpers = runpy.run_path(str(ROOT / 'research/acquire-kimi-primary.py'))
manifest = ROOT / 'research/manifests/gemma-history-reports.json'
if manifest.exists():
    raise FileExistsError(manifest)
rows = []
for name, identifier in [('gemma-1', '2403.08295v4'), ('gemma-2', '2408.00118v3'), ('gemma-3', '2503.19786v1')]:
    folder = ROOT / '.references/google-primary' / name / ('arxiv-' + identifier)
    for filename, kind in [('report.pdf', 'pdf'), ('version.html', 'abs')]:
        url = f'https://arxiv.org/{kind}/{identifier}'
        path = folder / filename
        data = helpers['fetch'](url, path)
        row = {'family': name, 'version': identifier, 'url': url, 'cache': path.relative_to(ROOT).as_posix(),
               'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data), 'state': 'acquired_not_read'}
        if kind == 'pdf':
            assert data.startswith(b'%PDF-')
            row['pages'] = helpers['pdf_pages'](path)
        rows.append(row)
manifest.write_text(json.dumps({'acquired_at': datetime.now(timezone.utc).isoformat(), 'files': rows,
                               'scope': 'Three fixed report versions verified against arXiv metadata; no full-reading claim or weights.'},
                              ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(rows, ensure_ascii=False))
