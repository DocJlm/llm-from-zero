"""Extract the two acquired primary PDFs, without claiming any page was read."""
import hashlib
import json
from pathlib import Path
import shutil

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-sparse-sources"
summaries = []
for stem in ["robertson-zaragoza-2009", "iir-ch11"]:
    source = BASE / (stem + ".pdf")
    target = BASE / "pdf-text" / stem
    target.mkdir(parents=True, exist_ok=False)
    reader = PdfReader(source)
    rows = []
    for number, page in enumerate(reader.pages, 1):
        content = page.extract_text(extraction_mode="layout")
        raw = (content + "\n").encode("utf-8")
        (target / f"p{number:03}.txt").write_bytes(raw)
        rows.append({"pdf_page": number, "text_lines": len(raw.decode("utf-8").splitlines()),
                     "text_sha256": hashlib.sha256(raw).hexdigest(),
                     "size_pt": [float(page.mediabox.width), float(page.mediabox.height)]})
    report = {"source": source.relative_to(ROOT).as_posix(), "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
              "pdf_pages": len(rows), "metadata": {str(k): str(v) for k, v in dict(reader.metadata or {}).items()},
              "pages": rows, "status": "extracted_not_read"}
    (target / "pages.json").write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    summaries.append({k: report[k] for k in ["source", "pdf_pages", "metadata", "status"]})
print(json.dumps({"pdfs": summaries, "pdftoppm": shutil.which("pdftoppm")}, ensure_ascii=False, indent=2))
