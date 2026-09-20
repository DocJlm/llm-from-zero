"""Acquire fixed DeepSeekMath v3 for subsequent reading; acquisition is not reading."""
import hashlib
import json
from pathlib import Path
import subprocess
from pypdf import PdfReader
import pypdfium2

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/grpo-primary/deepseekmath-v3'
OUT.mkdir(parents=True, exist_ok=True)
pdf = OUT / 'source.pdf'
url = 'https://arxiv.org/pdf/2402.03300v3'
if not pdf.exists():
    subprocess.run(['curl.exe', '--fail', '--location', '--silent', '--show-error', '--max-time', '90', url, '--output', str(pdf)], check=True)
assert pdf.read_bytes().startswith(b'%PDF-')
doc = PdfReader(pdf)
renderer = pypdfium2.PdfDocument(str(pdf))
items = []
for number, page in enumerate(doc.pages, 1):
    txt = OUT / f'page-{number:03}.txt'
    png = OUT / f'page-{number:03}.png'
    if not txt.exists():
        txt.write_text(page.extract_text(extraction_mode='layout'), encoding='utf-8')
    if not png.exists():
        renderer[number-1].render(scale=1.5).to_pil().save(png)
    for p in (txt, png):
        raw = p.read_bytes()
        items.append({'path': p.relative_to(ROOT).as_posix(), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
raw = pdf.read_bytes()
result = {'status': 'acquired_not_read', 'url': url, 'arxiv_version': '2402.03300v3',
          'metadata_checked': '2026-09-20 official arXiv history: v3 2024-04-27', 'pages': len(doc.pages),
          'pdf': {'path': pdf.relative_to(ROOT).as_posix(), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}, 'derived_files': items}
manifest = ROOT / 'research/manifests/grpo-primary-deepseekmath-acquisition.json'
with manifest.open('x', encoding='utf-8', newline='\n') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps({k:v for k,v in result.items() if k != 'derived_files'}))
