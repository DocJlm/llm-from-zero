"""Extract/render adopted PDFs, without inferring reading from preparation."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-rerank-sources"
renderer = shutil.which("pdftoppm")
assert renderer
records = []
for name in ["rrf-sigir-2009", "bert-reranking-v5"]:
    pdf = BASE / (name + ".pdf")
    reader = PdfReader(pdf)
    textdir = BASE / "pdf-text" / name
    textdir.mkdir(parents=True, exist_ok=True)
    renderdir = BASE / "rendered"
    renderdir.mkdir(exist_ok=True)
    pages = []
    for i, page in enumerate(reader.pages, 1):
        path = textdir / f"p{i:03}.txt"
        raw = (page.extract_text(extraction_mode="plain") or "").encode("utf-8")
        with path.open("xb") as stream:
            stream.write(raw)
        pages.append({"page": i, "path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
                      "sha256": hashlib.sha256(raw).hexdigest()})
    completed = subprocess.run([renderer, "-r", "140", "-png", str(pdf), str(renderdir / name)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=55)
    assert completed.returncode == 0, completed.stderr
    images = [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size,
               "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(renderdir.glob(name + "-*.png"))]
    assert len(images) == len(pages)
    records.append({"name": name, "pages": len(pages), "text": pages, "images": images, "stderr": completed.stderr})
record = {"date": "2026-10-06", "renderer": renderer, "papers": records, "reading_status": "preparation_only"}
with (BASE / "pdf-preparation-v1.json").open("xb") as stream:
    stream.write((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"papers": [{"name": r["name"], "pages": r["pages"]} for r in records],
                  "scope": "Extraction/rendering only"}, ensure_ascii=False))
