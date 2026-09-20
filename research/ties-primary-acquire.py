"""Acquire fixed TIES paper snapshots; acquisition is not reading."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess
from html.parser import HTMLParser
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/ties-primary"


def sha(body):
    return hashlib.sha256(body).hexdigest()


def get(url, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    # Windows curl uses the trusted Schannel certificate store; no TLS bypass.
    if target.exists():
        body = target.read_bytes()
        transfer = {"url_effective": url, "content_type": None, "reused_existing_snapshot": True}
    else:
        temporary = target.with_suffix(target.suffix + ".download")
        result = subprocess.run(["curl.exe", "--fail", "--silent", "--show-error", "--location", "--max-time", "60",
                                 "--output", str(temporary), "--write-out", "%{json}", url],
                                capture_output=True, text=True, encoding="utf-8", check=True)
        transfer = json.loads(result.stdout)
        temporary.replace(target)
        body = target.read_bytes()
    meta = {"url": url, "final_url": transfer["url_effective"], "content_type": transfer.get("content_type"),
            "bytes": len(body), "sha256": sha(body), "path": target.relative_to(ROOT).as_posix(),
            "transport": "Windows curl Schannel; existing snapshot reused where present"}
    return meta


def main():
    entries = []
    urls = [
        ("https://arxiv.org/abs/2306.01708v2", BASE/"arxiv-v2/metadata.html"),
        ("https://arxiv.org/pdf/2306.01708v2", BASE/"arxiv-v2/source.pdf"),
        ("https://proceedings.neurips.cc/paper_files/paper/2023/hash/1644c9af28ab7916874f6fd6228a9bcf-Abstract-Conference.html", BASE/"neurips-2023/metadata.html"),
        ("https://proceedings.neurips.cc/paper_files/paper/2023/file/1644c9af28ab7916874f6fd6228a9bcf-Paper-Conference.pdf", BASE/"neurips-2023/source.pdf"),
    ]
    for url, target in urls:
        entries.append(get(url, target))
    pages = {}
    normalized = {}
    for name in ["arxiv-v2", "neurips-2023"]:
        directory = BASE/name
        reader = PdfReader(directory/"source.pdf")
        pages[name] = len(reader.pages)
        normalized[name] = []
        for index, page in enumerate(reader.pages, 1):
            text = page.extract_text(extraction_mode="layout")
            target = directory/f"page-{index:03d}.txt"
            body = text.encode("utf-8")
            if target.exists():
                assert target.read_bytes() == body
            else:
                target.write_bytes(body)
            normalized[name].append("".join(text.split()))
            entries.append({"path": target.relative_to(ROOT).as_posix(), "sha256": sha(body), "bytes": len(body), "kind": "extracted_text", "page": index})
        # The formal conference version is the primary full-reading copy.
        if name == "neurips-2023":
            document = pdfium.PdfDocument(str(directory/"source.pdf"))
            for index in range(len(document)):
                target = directory/f"page-{index+1:03d}.png"
                if not target.exists():
                    image = document[index].render(scale=1.7).to_pil()
                    image.save(target)
                body = target.read_bytes()
                entries.append({"path": target.relative_to(ROOT).as_posix(), "sha256": sha(body), "bytes": len(body), "kind": "rendered_page", "page": index+1})
    class Links(HTMLParser):
        def __init__(self):
            super().__init__(); self.links = []
        def handle_starttag(self, tag, attrs):
            if tag == "a":
                href = dict(attrs).get("href", "")
                if "supplement" in href.lower():
                    self.links.append(href)
    parser = Links()
    parser.feed((BASE/"neurips-2023/metadata.html").read_text(encoding="utf-8"))
    same = [index+1 for index, (a,b) in enumerate(zip(normalized["arxiv-v2"], normalized["neurips-2023"])) if a == b]
    manifest = {"schema": "ties-primary-paper-acquisition-v1", "acquired_utc": datetime.now(timezone.utc).isoformat(),
                "status": "acquired_only_not_read", "arxiv_version": "2306.01708v2", "version_date": "2023-10-27",
                "primary_reading_version": "NeurIPS 2023 formal 23-page PDF", "pages": pages,
                "whitespace_normalized_equal_text_pages": same, "supplement_links": parser.links,
                "files": entries}
    target = ROOT/"research/manifests/ties-primary-paper-acquisition.json"
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2); stream.write("\n")
    print(json.dumps({"pages": pages, "same_pages": same, "supplement_links": parser.links,
                      "pdfs": [e for e in entries if e["path"].endswith(".pdf")]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
