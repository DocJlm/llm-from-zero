"""Acquire the explicitly versioned K2 report; no reading status is inferred."""

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

from pypdf import PdfReader
import pypdfium2 as pdfium


ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".references/moonshot-primary/Kimi-K2"
REPORT = CACHE / "arxiv-2507.20534v2"


def get_or_keep(url, path, pdf=False):
    if path.exists():
        body = path.read_bytes()
    else:
        with urlopen(Request(url, headers={"User-Agent": "llm-from-zero primary-source reading"}), timeout=90) as response:
            body = response.read()
        if pdf and not body.startswith(b"%PDF-"):
            raise ValueError("Expected a PDF, cache not written")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    return {"url": url, "cache": path.relative_to(ROOT).as_posix(), "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(), "state": "acquired_not_read"}


def main():
    files = [get_or_keep("https://arxiv.org/pdf/2507.20534v2", REPORT / "source.pdf", pdf=True),
             get_or_keep("https://arxiv.org/abs/2507.20534v2", REPORT / "arxiv-abs.html")]
    existing = json.loads((ROOT / "research/manifests/MoonshotAI--Kimi-K2.json").read_text(encoding="utf-8"))
    previous = ROOT / ".references/MoonshotAI/Kimi-K2/README.md"
    expected = next(f["sha256"] for f in existing["files"] if f["path"] == "README.md")
    data = previous.read_bytes()
    assert hashlib.sha256(data).hexdigest() == expected
    copy = CACHE / existing["commit"] / "README.md"
    if copy.exists():
        assert copy.read_bytes() == data
    else:
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(data)
    files.append({"repository": existing["repository"], "commit": existing["commit"],
                  "path": "README.md", "cache": copy.relative_to(ROOT).as_posix(), "bytes": len(data),
                  "sha256": expected, "state": "acquired_not_read",
                  "reuse_source": previous.relative_to(ROOT).as_posix(),
                  "existing_manifest": "research/manifests/MoonshotAI--Kimi-K2.json"})
    reader = PdfReader(REPORT / "source.pdf")
    pdf = pdfium.PdfDocument(REPORT / "source.pdf")
    for number, page in enumerate(reader.pages, 1):
        text = REPORT / f"page-{number:03}.txt"
        if not text.exists():
            text.write_text(page.extract_text() or "", encoding="utf-8")
        image = REPORT / f"page-{number:03}.png"
        if not image.exists():
            rendered = pdf[number - 1]
            bitmap = rendered.render(scale=1.55)
            bitmap.to_pil().save(image)
            bitmap.close()
            rendered.close()
    pdf.close()
    manifest = {"date": "2026-09-20", "arxiv_id": "2507.20534v2",
                "version_verified": "arXiv submission history: v1 2025-07-28; v2 2026-02-03, minor updates",
                "pages": len(reader.pages), "files": files,
                "scope": "Versioned report and reused fixed README; rendered/extracted does not mean read; no weights.",
                "pdf_metadata": {str(k): str(v) for k, v in (reader.metadata or {}).items()}}
    (ROOT / "research/manifests/kimi-k2-acquisition.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"pages": len(reader.pages), "pdf_sha256": files[0]["sha256"],
                      "readme_commit": existing["commit"]}))


if __name__ == "__main__":
    main()
