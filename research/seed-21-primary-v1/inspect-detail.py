"""Render one evidence detail for inspection, without altering the source PDF."""
import os as _book_tool_os
from pathlib import Path
import hashlib
import json
import subprocess
from PIL import Image

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
C = R / '.references/seed-21-primary-v1/details'
C.mkdir(parents=True, exist_ok=True)
prefix = C / 'page-61-high'
assert not prefix.with_suffix('.png').exists()
subprocess.run([
    (_book_tool_os.environ.get('LLM_BOOK_PDFTOPPM') or _book_tool_os.path.expanduser('~') + '\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\native\\poppler\\Library\\bin\\pdftoppm.exe'),
    '-f', '61', '-l', '61', '-singlefile', '-scale-to', '3600', '-png',
    str(R / '.references/seed-2x-primary-v1/papers/seed2.1-fresh.pdf'), str(prefix)
], check=True)
with Image.open(prefix.with_suffix('.png')) as im:
    w, h = im.size
    box = (int(.195*w), int(.710*h), int(.558*w), int(.802*h))
    im.crop(box).save(C / 'page-61-result-crop.png')
rows = [{'path': p.relative_to(R).as_posix(), 'bytes': p.stat().st_size,
         'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'kind': 'PDF_detail_render',
         'page': 61, 'source': '.references/seed-2x-primary-v1/papers/seed2.1-fresh.pdf'}
        for p in sorted(C.glob('*.png'))]
(D / 'detail-acquisition.json').write_text(json.dumps({'files': rows, 'crop_box': box,
    'status_at_creation': 'not_yet_viewed'}, indent=2) + '\n', encoding='utf-8', newline='\n')
print(json.dumps(rows, indent=2))
