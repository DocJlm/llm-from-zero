"""Cache a named primary PDF and extract page text; acquisition is not reading."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("name")
parser.add_argument("url")
args = parser.parse_args()
if not args.name or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for c in args.name):
    raise ValueError("name must be a simple lowercase cache label")
directory = ROOT / ".references/papers" / args.name
directory.mkdir(parents=True, exist_ok=True)
source = directory / "source.pdf"
if not source.exists():
    with urlopen(Request(args.url, headers={"User-Agent": "llm-from-zero source study"}), timeout=45) as response:
        blob = response.read()
    if not blob.startswith(b"%PDF-"):
        raise ValueError("Response is not a PDF; no source file written")
    source.write_bytes(blob)
else:
    blob = source.read_bytes()
reader = PdfReader(source)
for number, page in enumerate(reader.pages, 1):
    (directory / f"page-{number:03}.txt").write_text(page.extract_text() or "", encoding="utf-8")
record = {
    "source_url": args.url, "cache_label": args.name, "acquired_date": "2026-09-19",
    "source_path": str(source.relative_to(ROOT)).replace("\\", "/"),
    "sha256": hashlib.sha256(blob).hexdigest(), "bytes": len(blob), "pages": len(reader.pages),
    "pdf_metadata": {str(k): str(v) for k, v in (reader.metadata or {}).items()},
    "state": "downloaded_and_text_extracted_not_read",
}
manifest = ROOT / "research/manifests" / f"paper-{args.name}.json"
manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"cache": args.name, "pages": len(reader.pages), "sha256": record["sha256"],
                  "first_page_start": (reader.pages[0].extract_text() or "")[:180]}, ensure_ascii=False))
