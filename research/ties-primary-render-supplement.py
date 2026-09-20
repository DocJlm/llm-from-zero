"""Render the six historical appendix pages; never execute archive code."""
from pathlib import Path
import hashlib
import json
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT / '.references/ties-primary/supplement'
pdf = pdfium.PdfDocument(folder / 'source.pdf')
rows = []
for index in range(len(pdf)):
    target = folder / f'page-{index+1:03d}.png'
    if target.exists():
        raise FileExistsError(target)
    page = pdf[index]
    bitmap = page.render(scale=1.8)
    bitmap.to_pil().save(target)
    bitmap.close()
    page.close()
    rows.append({'page': index+1, 'path': target.relative_to(ROOT).as_posix(),
                 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
pdf.close()
with (ROOT/'research/manifests/ties-primary-supplement-render.json').open('x', encoding='utf-8') as out:
    json.dump({'source_sha256': hashlib.sha256((folder/'source.pdf').read_bytes()).hexdigest(),
               'scale': 1.8, 'pages': rows, 'status': 'rendered_not_yet_visually_read'}, out, indent=2)
print(json.dumps(rows))
