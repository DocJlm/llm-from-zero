"""Save fixed primary sources and page copies; acquisition is not reading."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/testtime-primary"
OUT = ROOT / "research/manifests/testtime-primary-acquisition.json"
PAPERS = [
    ("self-consistency-v4", "2203.11171v4"),
    ("training-verifiers-v2", "2110.14168v2"),
    ("testtime-scaling-v1", "2408.03314v1"),
    ("verify-step-by-step-v1", "2305.20050v1"),
]


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def download(item):
    name, version, kind = item
    path = BASE / f"{name}.{kind}"
    url = f"https://arxiv.org/{'abs' if kind == 'html' else 'pdf'}/{version}"
    row = {"id": name, "version": version, "url": url,
           "attempted_utc": datetime.now(timezone.utc).isoformat(),
           "reading_state": "acquired-is-not-read"}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (scholarly tutorial research)"})
        with urllib.request.urlopen(req, timeout=45) as response:
            data = response.read()
            row.update(status=response.status, final_url=response.url,
                       content_type=response.headers.get("Content-Type"))
        with path.open("xb") as handle:
            handle.write(data)
        row.update(identity(path))
        if kind == "pdf" and not data.startswith(b"%PDF"):
            raise ValueError("Response is not a PDF")
    except Exception as exc:
        row["error"] = repr(exc)
    return row


def main():
    if OUT.exists() or BASE.exists():
        raise FileExistsError("Acquisition paths already exist; inspect before retrying.")
    BASE.mkdir(parents=True)
    jobs = [(name, version, kind) for name, version in PAPERS for kind in ("html", "pdf")]
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(download, jobs))
    # PDF rendering is sequential: PDFium is not thread-safe.
    for row in rows:
        if "error" in row or not row.get("path", "").endswith(".pdf"):
            continue
        path = ROOT / row["path"]
        folder = BASE / row["id"]
        folder.mkdir()
        reader = PdfReader(path)
        doc = pdfium.PdfDocument(path)
        pages = []
        for i, page in enumerate(reader.pages):
            txt = folder / f"page-{i+1:03d}.txt"
            png = folder / f"page-{i+1:03d}.png"
            txt.write_text(page.extract_text(extraction_mode="plain") or "", encoding="utf-8")
            rendered = doc[i].render(scale=1.6)
            pil = rendered.to_pil()
            pil.save(png)
            pil.close()
            rendered.close()
            pages.append({"physical_page": i+1, "text": identity(txt),
                          "image": identity(png), "reading_state": "unread"})
        doc.close()
        row.update(page_count=len(pages), pages=pages)
    with OUT.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump({"created_utc": datetime.now(timezone.utc).isoformat(),
                   "notice": "Version entries inspected; PDFs require actual reading recorded separately.",
                   "records": rows}, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    for row in rows:
        print(json.dumps({k: v for k, v in row.items() if k != "pages"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
