"""Cache verified Gemini report versions and official card pages; not reading."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
from urllib.request import Request, urlopen

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references/google-primary/gemini'
SOURCES = []
for name, version in [('gemini-1', '2312.11805v5'), ('gemini-1-5', '2403.05530v5'), ('gemini-2-5', '2507.06261v6')]:
    for filename, kind in [('report.pdf', 'pdf'), ('version.html', 'abs')]:
        SOURCES.append((f'{name}/{version}/{filename}', f'https://arxiv.org/{kind}/{version}'))
for name, url in [('cards-index', 'https://deepmind.google/models/model-cards/'),
                  ('gemini-3-8-flash-card', 'https://deepmind.google/models/model-cards/gemini-3-8-flash/'),
                  ('gemini-3-1-pro-card', 'https://deepmind.google/models/model-cards/gemini-3-1-pro/'),
                  ('gemini-3-pro-card', 'https://deepmind.google/models/model-cards/gemini-3-pro/')]:
    SOURCES.append((f'web-20260920/{name}.html', url))

def fetch(item):
    name, url = item
    path = BASE / name
    if not path.exists():
        with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero primary-source reading'}), timeout=50) as response:
            data = response.read(60_000_001)
        assert len(data) <= 60_000_000
        if path.suffix == '.pdf':
            assert data.startswith(b'%PDF-')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    data = path.read_bytes()
    row = {'cache': path.relative_to(ROOT).as_posix(), 'url': url,
           'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'state': 'acquired_not_read'}
    if path.suffix == '.pdf':
        pdf = PdfReader(path)
        folder = path.parent / 'report-pages'
        folder.mkdir(exist_ok=True)
        for i, page in enumerate(pdf.pages, 1):
            (folder / f'page-{i:03}.txt').write_text(page.extract_text() or '', encoding='utf-8')
        row['pages'] = len(pdf.pages)
    return row

with ThreadPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(fetch, SOURCES))
record = {'acquired_at': datetime.now(timezone.utc).isoformat(), 'files': results,
          'scope': 'Three fixed historical report versions and four official pages. Downloads/index/abstracts do not imply full reading.'}
(ROOT/'research/manifests/gemini-primary.json').write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(results, ensure_ascii=False, indent=2))
