"""Freeze two original model-merging papers. Acquisition does not mark them read."""
import hashlib
import json
from pathlib import Path
import urllib.request
from pypdf import PdfReader
import pypdfium2

ROOT = Path(__file__).resolve().parents[1]
papers = [("model-soups-v3", "2203.05482v3", "2022-07-01"),
          ("task-arithmetic-v3", "2212.04089v3", "2023-03-31")]

def record(path):
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

for name, identifier, version_date in papers:
    dest = ROOT / ".references/merging-primary" / name
    dest.mkdir(parents=True, exist_ok=False)
    acquired = {}
    for kind, filename in [("abs", "abstract.html"), ("pdf", "source.pdf")]:
        request = urllib.request.Request(f"https://arxiv.org/{kind}/{identifier}", headers={"User-Agent": "Mozilla/5.0 research-reading"})
        payload = urllib.request.urlopen(request, timeout=50).read()
        path = dest / filename
        with path.open("xb") as handle:
            handle.write(payload)
        acquired[kind] = record(path)
    pdf = dest / "source.pdf"
    assert pdf.read_bytes().startswith(b"%PDF")
    reader, renderer = PdfReader(pdf), pypdfium2.PdfDocument(str(pdf))
    pages = []
    for i, page in enumerate(reader.pages):
        txt, png = dest / f"page-{i+1:03}.txt", dest / f"page-{i+1:03}.png"
        with txt.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(page.extract_text(extraction_mode="layout"))
        renderer[i].render(scale=1.75).to_pil().save(png)
        pages.append({"page": i+1, "text": record(txt), "image": record(png)})
    manifest = {"status": "acquired_not_read", "date": "2026-09-20", "version": identifier,
                "version_date": version_date, "sources": acquired, "pages": pages,
                "reading_scope": "Only abstract/metadata entry checked before download; body not yet read."}
    with (ROOT / "research/manifests" / f"merging-primary-{name}.json").open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"version": identifier, "pages": len(pages), "pdf": acquired["pdf"]}), flush=True)
