"""Cache fixed original sources; acquiring a file is not reading it."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[2]
SOURCES = [
    ("layernorm-v1", "https://arxiv.org/pdf/1607.06450v1", "pdf", [1, 2, 3, 4]),
    ("rmsnorm-v1", "https://arxiv.org/pdf/1910.07467v1", "pdf", [1, 2, 3, 4]),
    ("prenorm-v1", "https://arxiv.org/pdf/2002.04745v1", "pdf", [1, 2, 3, 4, 5]),
    ("residual-v3", "https://arxiv.org/pdf/1603.05027v3", "pdf", [1, 2, 3, 4]),
    ("glu-v1", "https://arxiv.org/pdf/2002.05202v1", "pdf", [1, 2, 3, 4, 5, 6]),
    ("nanogpt-model", "https://raw.githubusercontent.com/karpathy/nanoGPT/3adf61e154c3fe3fca428ad6bc3818b27a3b8291/model.py", "py", []),
    ("torch-layernorm", "https://docs.pytorch.org/docs/2.8/generated/torch.nn.LayerNorm.html", "html", []),
    ("torch-rmsnorm", "https://docs.pytorch.org/docs/2.8/generated/torch.nn.RMSNorm.html", "html", []),
]
for label, url, extension, wanted in SOURCES:
    directory = ROOT / ".references/transformer-block-primary" / label
    manifest = ROOT / "research/manifests" / f"transformer-block-{label}.json"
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
    record = {"url": url, "acquired_date": "2026-09-20", "cache_path": destination.relative_to(ROOT).as_posix(),
              "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "state": "acquired_not_read"}
    if extension == "pdf":
        pdf = PdfReader(destination)
        record["pages"] = len(pdf.pages)
        renders = pdfium.PdfDocument(destination)
        for number, page in enumerate(pdf.pages, 1):
            (directory / f"page-{number:03}.txt").write_text(page.extract_text() or "", encoding="utf-8")
            if number in wanted:
                visual = renders[number - 1]
                bitmap = visual.render(scale=1.6)
                bitmap.to_pil().save(directory / f"page-{number:03}.png")
                bitmap.close()
                visual.close()
        renders.close()
    if label == "nanogpt-model":
        record["commit"] = "3adf61e154c3fe3fca428ad6bc3818b27a3b8291"
    manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False))
