"""Fix five selected IIR pages; importing the previous helper does not redownload v1."""
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import json
from pathlib import Path
import runpy

helper = runpy.run_path(str(Path(__file__).with_name("acquire-application-sparse-sources.py")))
base = helper["BASE"]
names = [
    ("tokenization", "tokenization-1"),
    ("idf", "inverse-document-frequency-1"),
    ("tf", "term-frequency-and-weighting-1"),
    ("inverted", "a-first-take-at-building-an-inverted-index-1"),
    ("tfidf", "tf-idf-weighting-1"),
]
items = [(f"iir-{name}.html", f"https://nlp.stanford.edu/IR-book/html/htmledition/{slug}.html")
         for name, slug in names]
with ThreadPoolExecutor(max_workers=3) as pool:
    rows = list(pool.map(helper["acquire"], items))
with (base / "acquisition-iir-basics-v1.json").open("xb") as stream:
    stream.write((json.dumps(rows, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


class Figures(HTMLParser):
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img" and any(term in attrs.get("alt", "") for term in
                               ["begin{figure}", "includegraphics"]):
            print(json.dumps({"source_page": self.page, **attrs}, ensure_ascii=False))


for row in rows:
    print(json.dumps({key: row[key] for key in ["name", "status", "sha256", "text_lines", "error"] if key in row}))
    if row["status"] == "downloaded_not_read":
        parser = Figures()
        parser.page = row["name"]
        parser.feed((base / row["name"]).read_text(encoding="utf-8"))
