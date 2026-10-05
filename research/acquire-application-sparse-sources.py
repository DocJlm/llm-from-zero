"""Fix public primary sources locally. Acquisition does not mark them read."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-sparse-sources"
BASE.mkdir(parents=True, exist_ok=True)
SOURCES = [
    ("robertson-publications.html", "https://www.staff.city.ac.uk/~sbrp622/pubs.html"),
    ("robertson-zaragoza-2009.pdf", "https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf"),
    ("iir-bm25.html", "https://nlp.stanford.edu/IR-book/html/htmledition/okapi-bm25-a-non-binary-model-1.html"),
    ("iir-ch11.pdf", "https://nlp.stanford.edu/IR-book/pdf/11prob.pdf"),
    ("lucene-10.3.0-bm25.html", "https://lucene.apache.org/core/10_3_0/core/org/apache/lucene/search/similarities/BM25Similarity.html"),
    ("lucene-10.3.0-BM25Similarity.java", "https://raw.githubusercontent.com/apache/lucene/releases/lucene/10.3.0/lucene/core/src/java/org/apache/lucene/search/similarities/BM25Similarity.java"),
]


class SourceText(HTMLParser):
    """Preserve visible text and formula image alt strings without extra dependencies."""
    blocks = {"p", "div", "li", "tr", "section", "h1", "h2", "h3", "h4", "pre", "br", "hr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.links, self.hidden = [], [], 0
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {"script", "style"}:
            self.hidden += 1
        if self.hidden:
            return
        if tag in self.blocks:
            self.parts.append("\n")
        if tag == "img":
            self.parts.append("[image alt: " + attrs.get("alt", "") + "]")
        if tag == "a" and "href" in attrs:
            self.anchor = {"href": attrs["href"], "text": ""}

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = max(0, self.hidden - 1)
            return
        if self.hidden:
            return
        if tag in self.blocks:
            self.parts.append("\n")
        if tag == "a" and self.anchor is not None:
            self.anchor["text"] = self.anchor["text"].strip()
            self.links.append(self.anchor)
            self.anchor = None

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)
            if self.anchor is not None:
                self.anchor["text"] += data


def acquire(item):
    name, url = item
    path = BASE / name
    record = {"name": name, "url": url, "attempted_utc": datetime.now(timezone.utc).isoformat(),
              "reading_status": "acquisition_only"}
    try:
        if path.exists():
            raise FileExistsError("Refuse to replace fixed bytes: " + name)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Book research source verification)"})
        with urllib.request.urlopen(req, timeout=35) as response:
            raw = response.read()
            record.update(final_url=response.url, http_status=response.status,
                          content_type=response.headers.get("Content-Type"))
        if name.endswith(".pdf"):
            assert raw.startswith(b"%PDF"), "Not a PDF response"
        if name.endswith(".java"):
            assert b"class BM25Similarity" in raw, "Not the selected source"
        path.write_bytes(raw)
        record.update(path=path.relative_to(ROOT).as_posix(), bytes=len(raw),
                      sha256=hashlib.sha256(raw).hexdigest())
        if name.endswith(".html"):
            parser = SourceText()
            parser.feed(raw.decode("utf-8"))
            text = "".join(parser.parts)
            text_path = path.with_suffix(".txt")
            text_path.write_bytes(text.encode("utf-8"))
            record["extracted_text"] = text_path.relative_to(ROOT).as_posix()
            record["text_lines"] = len(text.splitlines())
            record["links"] = parser.links
        record["status"] = "downloaded_not_read"
    except Exception as exc:
        record.update(status="failed", error=type(exc).__name__ + ": " + str(exc))
    return record


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(acquire, SOURCES))
    target = BASE / "acquisition-v1.json"
    with target.open("xb") as stream:
        stream.write((json.dumps(results, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    for row in results:
        print(json.dumps({k: row[k] for k in ["name", "status", "bytes", "sha256", "text_lines", "error"] if k in row}))
