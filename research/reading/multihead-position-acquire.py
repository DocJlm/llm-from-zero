"""Cache fixed primary material for chapters 603/604; does not record reading."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

from pypdf import PdfReader
import pypdfium2 as pdfium

root = Path(__file__).resolve().parents[2]
sources = [
    ("attention-v7", "https://arxiv.org/pdf/1706.03762v7", "pdf"),
    ("roformer-v1", "https://arxiv.org/pdf/2104.09864v1", "pdf"),
    ("nanogpt-model", "https://raw.githubusercontent.com/karpathy/nanoGPT/3adf61e154c3fe3fca428ad6bc3818b27a3b8291/model.py", "py"),
]
for label, url, extension in sources:
    directory = root / ".references/multihead-position-primary" / label
    manifest = root / "research/manifests" / f"multihead-position-{label}.json"
    if manifest.exists():
        print(f"Preserved {manifest.name}")
        continue
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / ("source." + extension)
    if destination.exists():
        raise FileExistsError(destination)
    with urlopen(Request(url, headers={"User-Agent": "llm-from-zero primary reading"}), timeout=60) as response:
        data = response.read()
    if extension == "pdf" and not data.startswith(b"%PDF-"):
        raise ValueError("Not a PDF response")
    destination.write_bytes(data)
    record = {"url": url, "acquired_date": "2026-09-19", "cache_path": destination.relative_to(root).as_posix(),
              "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "state": "acquired_not_read"}
    if extension == "pdf":
        pdf = PdfReader(destination)
        record["pages"] = len(pdf.pages)
        renders = pdfium.PdfDocument(destination)
        for number, page in enumerate(pdf.pages, 1):
            (directory / f"page-{number:03}.txt").write_text(page.extract_text() or "", encoding="utf-8")
            visual = renders[number - 1]
            bitmap = visual.render(scale=1.6)
            bitmap.to_pil().save(directory / f"page-{number:03}.png")
            bitmap.close()
            visual.close()
        renders.close()
    else:
        record["commit"] = "3adf61e154c3fe3fca428ad6bc3818b27a3b8291"
    manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False))
