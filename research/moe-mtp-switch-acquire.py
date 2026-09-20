"""Acquire a fixed official PDF and render pages; no reading-status assignment."""
from pathlib import Path
import datetime
import hashlib
import json
import urllib.request
import pypdf
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/modern-architectures/moe-mtp/switch-v3"
URL = "https://arxiv.org/pdf/2101.03961v3"
BASE.mkdir(parents=True, exist_ok=True)
source = BASE / "source.pdf"
if not source.exists():
    with urllib.request.urlopen(URL, timeout=60) as response:
        data = response.read()
    assert data.startswith(b"%PDF")
    source.write_bytes(data)
reader = pypdf.PdfReader(source)
render = pdfium.PdfDocument(str(source))
pages = []
for i, page in enumerate(reader.pages, 1):
    text = BASE / f"page-{i:03d}.txt"
    image = BASE / f"page-{i:03d}.png"
    if not text.exists():
        text.write_text(page.extract_text() or "", encoding="utf8")
    if not image.exists():
        surface = render[i-1]
        bitmap = surface.render(scale=110/72)
        bitmap.to_pil().save(image)
        bitmap.close()
        surface.close()
    pages.append({"page": i, "text": str(text.relative_to(ROOT)),
                  "text_sha256": hashlib.sha256(text.read_bytes()).hexdigest(),
                  "image": str(image.relative_to(ROOT)),
                  "image_sha256": hashlib.sha256(image.read_bytes()).hexdigest()})
manifest = {"title": "Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity",
            "version": "arXiv:2101.03961v3", "version_date": "2022-06-16",
            "url": URL, "acquired_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "pdf": str(source.relative_to(ROOT)), "pdf_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "page_count": len(pages), "render_dpi": 110, "status": "acquired_not_read", "pages": pages}
target = ROOT / "research/manifests/moe-mtp-switch-v3.json"
target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
print(json.dumps({"pages": len(pages), "pdf_sha256": manifest["pdf_sha256"], "manifest": str(target)}, ensure_ascii=False))
