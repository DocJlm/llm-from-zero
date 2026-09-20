"""Acquire fixed primary papers; downloading does not establish reading."""
from pathlib import Path
import hashlib, json, urllib.request
from datetime import datetime, timezone
from pypdf import PdfReader
import pypdfium2

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references/rl-foundations-primary'
PAPERS = {
    'reinforce-1992': {
        'url': 'https://link.springer.com/content/pdf/10.1007/BF00992696.pdf',
        'version': 'Machine Learning 8, 229–256 (1992), DOI 10.1007/BF00992696',
    },
    'ppo-v2': {
        'url': 'https://arxiv.org/pdf/1707.06347v2',
        'version': 'arXiv 1707.06347v2, 2017-08-28',
    },
}
def identity(path):
    raw = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

for key, info in PAPERS.items():
    dest = BASE / key
    dest.mkdir(parents=True, exist_ok=False)
    req = urllib.request.Request(info['url'], headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=60) as response:
        raw = response.read()
        final_url = response.url
    assert raw.startswith(b'%PDF'), (key, raw[:80])
    pdf = dest / 'source.pdf'
    pdf.write_bytes(raw)
    reader = PdfReader(pdf)
    renderer = pypdfium2.PdfDocument(str(pdf))
    pages = []
    for i, page in enumerate(reader.pages, 1):
        txt, png = dest/f'page-{i:03}.txt', dest/f'page-{i:03}.png'
        txt.write_text(page.extract_text(extraction_mode='layout'), encoding='utf8')
        renderer[i-1].render(scale=1.5).to_pil().save(png)
        pages.append({'page': i, 'text': identity(txt), 'image': identity(png)})
    manifest = {'status': 'acquired_not_read', 'retrieved_utc': datetime.now(timezone.utc).isoformat(),
                **info, 'final_url': final_url, 'pdf': identity(pdf), 'pages': pages}
    target = ROOT / f'research/manifests/rl-foundations-primary-{key}.json'
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({'key': key, 'pages': len(pages), 'pdf': identity(pdf)}, ensure_ascii=False))
