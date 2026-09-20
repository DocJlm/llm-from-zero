"""Archive original reports for reading; acquiring is not a completed reading record."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
REPORTS = {
    "gpt-2018": "https://cdn.openai.com/research-covers/language-unsupervised/language_understanding_paper.pdf",
    "gpt-oss-v1": "https://arxiv.org/pdf/2508.10925v1",
    "gpt-2-2019": "https://cdn.openai.com/better-language-models/language-models.pdf",
    "gpt-3-v4": "https://arxiv.org/pdf/2005.14165v4",
}


def acquire(name, url):
    manifest = ROOT / "research/manifests" / f"{name}.json"
    if manifest.exists():
        print(f"Preserved {manifest.name}")
        return
    dest = ROOT / ".references/papers" / name
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / "source.pdf"
    assert not target.exists(), "Inspect unmanifested source before retrying"
    with urlopen(Request(url, headers={"User-Agent": "llm-from-zero research"}), timeout=45) as response:
        data = response.read(30_000_001)
        resolved = response.geturl()
    assert len(data) <= 30_000_000 and data.startswith(b"%PDF-")
    target.write_bytes(data)
    pdf = PdfReader(target)
    renders = pdfium.PdfDocument(target)
    for i, page in enumerate(pdf.pages, 1):
        (dest / f"page-{i:03}.txt").write_text(page.extract_text() or "", encoding="utf-8")
        renders[i-1].render(scale=1.5).to_pil().save(dest / f"page-{i:03}.png")
    record = {
        "url": url, "resolved_url": resolved,
        "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
        "pages": len(pdf.pages), "cache": target.relative_to(ROOT).as_posix(),
        "state": "acquired_not_read", "acquired_at": datetime.now(timezone.utc).isoformat(),
    }
    manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record))


if __name__ == "__main__":
    for name, url in REPORTS.items():
        acquire(name, url)
