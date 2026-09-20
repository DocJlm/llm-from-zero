"""Acquire the ICML 2024 DARE primary PDF; acquisition is not reading."""
from pathlib import Path
import hashlib
import json
import urllib.request
from pypdf import PdfReader
import pypdfium2

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.references/dare-primary/paper'
DEST.mkdir(parents=True, exist_ok=False)
def record(p):
    raw = p.read_bytes()
    return {'path': p.relative_to(ROOT).as_posix(), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

urls = {
    'venue.html': 'https://proceedings.mlr.press/v235/yu24p.html',
    'arxiv-entry.html': 'https://arxiv.org/abs/2311.03099v3',
    'source.pdf': 'https://raw.githubusercontent.com/mlresearch/v235/main/assets/yu24p/yu24p.pdf',
}
sources = []
for name, url in urls.items():
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 primary-paper-study'})
    raw = urllib.request.urlopen(req, timeout=50).read()
    with (DEST/name).open('xb') as f:
        f.write(raw)
    sources.append({'url': url, **record(DEST/name)})
assert (DEST/'source.pdf').read_bytes().startswith(b'%PDF')
reader = PdfReader(DEST/'source.pdf')
renderer = pypdfium2.PdfDocument(str(DEST/'source.pdf'))
pages = []
for i, p in enumerate(reader.pages):
    txt, png = DEST/f'page-{i+1:03}.txt', DEST/f'page-{i+1:03}.png'
    with txt.open('x', encoding='utf8', newline='\n') as f:
        f.write(p.extract_text(extraction_mode='layout'))
    renderer[i].render(scale=1.75).to_pil().save(png)
    pages.append({'page': i+1, 'text': record(txt), 'image': record(png)})
manifest = {'status': 'acquired_not_read', 'date': '2026-09-20',
            'version': 'PMLR 235:57755–57775, ICML 2024 final',
            'arxiv_latest_metadata_only': '2311.03099v3 2024-06-13; did not assume PDF byte equality',
            'sources': sources, 'pages': pages,
            'reading_scope': 'Bibliographic entry and abstract only, body not yet read'}
with (ROOT/'research/manifests/dare-primary-paper.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)
print(json.dumps({'pages': len(pages), 'sources': sources}, ensure_ascii=False))
