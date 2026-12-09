"""Run from the repository root against the matching catalog and production build."""
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

class ReadingList(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.field = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "li":
            self.rows.append(dict(title="", version="", host=""))
        if tag == "a":
            assert a.get("target") == "_blank" and {"noopener", "noreferrer"} <= set(a["rel"].split())
            self.rows[-1]["url"] = a["href"]
            self.field = "title"
        if tag == "span" and a.get("class") in ("version", "host"):
            self.field = a["class"]

    def handle_data(self, data):
        if self.field:
            self.rows[-1][self.field] += data

    def handle_endtag(self, tag):
        if tag in ("a", "span"):
            self.field = None

def check(baseline, filename=None):
    from urllib.parse import urlsplit
    raw = Path("docs/.vitepress/theme/data/catalog.json").read_bytes()
    pages = json.loads(raw)
    report = dict(commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
                  catalog_sha256=hashlib.sha256(raw).hexdigest(), pages=len(pages), empty=[], sources=0,
                  exact_main_href=0, panels=0, panel_entries=0, no_main_match=0, http=[])
    for page in pages:
        doc = Path("docs/.vitepress/dist/zh-cn", page["slug"]+".html").read_text("utf8")
        panels = re.findall(r'<details class="source-list"[^>]*>.*?</details>', doc, re.S)
        if page["kind"] == "navigation":
            assert not panels
            continue
        sources = page["sources"]
        if not sources:
            report["empty"].append(page["id"])
        body = doc.split("<main ",1)[1].split("</main>",1)[0]
        anchors = {unescape(u) for u in re.findall(r'<a [^>]*?href="([^"]+)"',body)}
        hits = sum(s["url"] in anchors for s in sources)
        report["sources"] += len(sources)
        report["exact_main_href"] += hits
        report["no_main_match"] += int(bool(sources) and hits == 0)
        report["panels"] += len(panels)
        if baseline:
            assert not panels
            continue
        assert sources and len(panels)==1 and panels[0] not in body, page["id"]
        parser = ReadingList()
        parser.feed(panels[0])
        assert len(sources)==len(parser.rows), page["id"]
        for s, row in zip(sources, parser.rows, strict=True):
            host = urlsplit(s["url"]).hostname
            if s["url"].startswith("http:"):
                report["http"].append(page["id"])
                host += " · HTTP"
            expected = dict(url=s["url"], title=s["title"].strip(), host=host,
                            version=str(s["version"]).removesuffix("T00:00:00.000Z").strip())
            assert row == expected, (page["id"], row, expected)
            report["panel_entries"] += 1
    print(report)
    suffix = "before" if baseline else "after"
    Path(__file__).with_name(filename or f"intro-sources-{suffix}.json").write_bytes(
        (json.dumps(report, ensure_ascii=False, indent=2)+"\n").encode())

if __name__ == "__main__":
    assert sys.argv[1:] in ([], ["--baseline"])
    check("--baseline" in sys.argv)
