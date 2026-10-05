"""Prepare PDF text/renderings and the saved article body, not reading claims."""
import os as _book_tool_os
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-agent-control-sources"
POPPLER = Path((_book_tool_os.environ.get('LLM_BOOK_PDFTOPPM') or _book_tool_os.path.expanduser('~') + '\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\native\\poppler\\Library\\bin\\pdftoppm.exe'))
TARGET = BASE / "preparation.json"
assert not TARGET.exists() and POPPLER.is_file()


def spec(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


documents = []
for name in ["react-2210.03629v3", "reflexion-neurips2023"]:
    pdf = BASE / (name + ".pdf")
    directory = BASE / name
    directory.mkdir()
    reader = PdfReader(pdf)
    for i, page in enumerate(reader.pages, 1):
        (directory / f"page-{i:02d}.txt").write_bytes((page.extract_text() or "").encode("utf-8"))
    subprocess.run([str(POPPLER), "-png", "-r", "120", str(pdf), str(directory / "page")], check=True,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    documents.append({"source": spec(pdf), "pages": len(reader.pages),
                      "prepared": [spec(p) for p in sorted(directory.iterdir())], "reading_status": "not_yet_read"})
class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_main = False
        self.skipping = 0
        self.parts = []
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.in_main = True
        if not self.in_main:
            return
        if tag in ["script", "style"]:
            self.skipping += 1
        if tag == "img" and not self.skipping:
            attrs = dict(attrs)
            self.images.append({k: attrs.get(k) for k in ["alt", "src", "srcset"]})
        if tag in ["h1", "h2", "h3", "h4", "p", "li", "div", "figure"]:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ["script", "style"] and self.skipping:
            self.skipping -= 1
        if tag == "main":
            self.in_main = False
        if self.in_main and tag in ["h1", "h2", "h3", "h4", "p", "li", "div", "figure"]:
            self.parts.append("\n")

    def handle_data(self, value):
        if self.in_main and not self.skipping:
            self.parts.append(value)


html = BASE / "building-effective-agents.html"
article = Article()
article.feed(html.read_text(encoding="utf-8"))
text = "\n".join(line.strip() for line in "".join(article.parts).splitlines() if line.strip())
assert "What are agents?" in text and "Appendix" in text
path = BASE / "building-effective-agents-body.txt"
path.write_bytes(text.encode("utf-8"))
images = article.images
data = {"pdfs": documents, "article_body": spec(path), "article_images": images,
        "scope": "Prepared readable files only; actual complete/partial reading requires separate notes."}
TARGET.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"pdfs": [{"name": x["source"]["path"], "pages": x["pages"]} for x in documents],
                  "article_body_characters": len(text), "article_images": images}, ensure_ascii=False, indent=2))
