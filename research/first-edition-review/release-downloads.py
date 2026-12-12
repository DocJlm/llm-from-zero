"""Follow book download links in a local Pages rehearsal, including the separately staged assets."""
import argparse
from collections import Counter, defaultdict
from filecmp import cmp as files_equal
from functools import partial
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import import_module
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urljoin, urlsplit
from urllib.request import urlopen

from part17_reader_zip import HERE, read, write, digest

BOOK = "/llm-from-zero/"
PUBLIC = "https://github.com/DocJlm/llm-from-zero/releases/download/"
SCRIPT = HERE / "release-downloads-browser.js"


class ZipLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.item = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            fields = dict(attrs)
            href = fields.get("href", "")
            if urlsplit(href).path.lower().endswith(".zip"):
                self.item = {"href": href, "target": fields.get("target", ""), "text": []}

    def handle_data(self, text):
        if self.item is not None:
            self.item["text"].append(text)

    def handle_endtag(self, tag):
        if tag == "a" and self.item is not None:
            self.rows.append((self.item["href"], "".join(self.item["text"]).strip(), self.item["target"]))
            self.item = None


def anchors(folder, path):
    html = (folder / path).read_text("utf-8")
    body = re.search(r"<main\b[^>]*>.*?</main>", html, re.S)
    if body is None:
        assert not re.search(r'<a\b[^>]*\bhref="[^"]+\.zip"', html), path
        return []
    parser = ZipLinks()
    parser.feed(body.group())
    parser.close()
    return parser.rows


def inventory(stage, prefix="answer-windows"):
    normal, pages = stage.parent / "normal", stage / "pages"
    proof = read(HERE / f"{prefix}-stage.json")
    assert digest(stage / "manifest.json") == proof["manifest_sha256"]
    manifest = read(stage / "manifest.json")
    assert not manifest["uploaded"]
    urls = {BOOK + item["path"]: item for item in manifest["release"]}
    normal_inventory = {row["path"]: row for row in read(HERE / f"{prefix}-downloads.json")["files"]}
    assert len(urls) == len(manifest["release"])
    for href, item in urls.items():
        row = normal_inventory[item["path"]]
        assert row["bytes"] == item["bytes"] and row["sha256"] == item["sha256"]
        assert href == BOOK + item["path"] and item["name"] == Path(item["path"]).name
        assert item["url"] == PUBLIC + manifest["tag"] + "/" + item["name"]
        assert not (pages / item["path"]).exists()
    entries = []
    files = sorted(p.relative_to(normal).as_posix() for p in (normal / "zh-cn").rglob("*.html"))
    assert files == sorted(p.relative_to(pages).as_posix() for p in (pages / "zh-cn").rglob("*.html"))
    local = defaultdict(set)
    moved = Counter()
    local_links = retained = external = 0
    for path in files:
        before, after = anchors(normal, path), anchors(pages, path)
        assert len(before) == len(after), path
        links = []
        for (href, label, target), actual in zip(before, after, strict=True):
            key = urljoin(BOOK + path, href)
            item = urls.get(key)
            if item:
                assert actual == (item["url"], label, "_blank"), (path, actual)
                links.append(dict(url=item["url"], label=label, target="_blank"))
                moved[item["name"]] += 1
            else:
                assert actual == (href, label, target), (path, actual)
            if key.startswith(BOOK):
                local[key[len(BOOK):]].add(path)
                local_links += 1
                retained += int(item is None)
            else:
                external += 1
        if links:
            href = BOOK + path.removesuffix(".html")
            entries.append(dict(path=path, href=href, directory="/".join(path.split("/")[:2])+"/", links=links))
    assert dict(local) == {k:set(row["from_pages"]) for k,row in normal_inventory.items()}
    assert set(moved) == {row["name"] for row in manifest["release"]}
    return dict(commit=proof["regular"], manifest_sha256=proof["manifest_sha256"], html_files=len(files),
                unique_book_zips=len(local), book_zip_anchors=local_links, kept_site_anchors=retained,
                release_anchors=sum(moved.values()), other_zip_anchors=external, pages=entries), manifest["release"]


class AssetHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, folder, allowed, served, **kwargs):
        self.folder = folder
        self.allowed = allowed
        self.served = served
        super().__init__(*args, **kwargs)

    def log_message(self, *args):
        pass

    def do_GET(self):
        name = self.path.removeprefix("/")
        if name not in self.allowed:
            self.send_error(404)
            return
        item = self.allowed[name]
        with (self.folder / name).open("rb") as source:
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
            self.send_header("Content-Length", str(item["bytes"]))
            self.end_headers()
            shutil.copyfileobj(source, self.wfile, length=1 << 20)
        self.served.append(name)


def browser(stage, port, cli, entries, assets, scratch=None):
    allowed = {row["name"]:row for row in assets}
    served = []
    handler = partial(AssetHandler, folder=stage / "release", allowed=allowed, served=served)
    base = f"http://127.0.0.1:{port}" + BOOK
    with urlopen(base + entries[0]["path"], timeout=15) as response:
        assert response.read() == (stage / "pages" / entries[0]["path"]).read_bytes()
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, TemporaryDirectory(dir=scratch or stage.parent) as work:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            dest = Path(work)
            config = dict(base=base, assets=assets, pages=entries, saveTo=dest.as_posix(),
                          fixture=f"http://127.0.0.1:{server.server_port}")
            runner = dest / "clicks.js"
            runner.write_text(SCRIPT.read_text("utf-8").replace("__CONFIG__", json.dumps(config, ensure_ascii=False)),
                              encoding="utf-8")
            trace = import_module("kimi-sparse").exercise(str(cli), runner)
        finally:
            server.shutdown()
            worker.join()
        assert Counter(served) == Counter(allowed.keys()), served
        for row in trace["saved"]:
            saved = dest / row["name"]
            item = allowed[row["name"]]
            assert saved.is_file() and saved.stat().st_size == item["bytes"]
            assert files_equal(saved, stage / "release" / item["name"], shallow=False), item["name"]
            row["matches_staged_file_bytes"] = True
            row["sha256"] = digest(saved)
            row["bytes"] = saved.stat().st_size
            assert row["sha256"] == item["sha256"], row["name"]
        assert len(trace["saved"]) == len(allowed)
        return trace


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("cli", type=Path)
    parser.add_argument("--port", type=int, default=4293)
    parser.add_argument("--scratch", type=Path, help="Existing directory for the temporary browser downloads")
    parser.add_argument("--evidence-prefix", default="answer-windows")
    parser.add_argument("--out", type=Path, default=HERE / "release-downloads.json")
    args = parser.parse_args()
    stage = args.stage.resolve(strict=True)
    report, assets = inventory(stage, args.evidence_prefix)
    print(len(report["pages"]), report["release_anchors"], len(assets), flush=True)
    scratch = args.scratch.resolve(strict=True) if args.scratch else stage.parent
    report["browser"] = browser(stage, args.port, args.cli.resolve(strict=True), report["pages"], assets, scratch)
    report["scope"] = ("Parsed rendered Chinese main content in both builds. Opened each attachment-bearing page "
                       "from its catalog by client navigation. Each distinct release URL was activated in Chromium. "
                       "The local browser intercepted the exact GitHub URL and redirected to the staged file over "
                       "loopback; public hosting, redirects and permissions remain to be verified at publication.")
    report["reader_script_sha256"] = digest(SCRIPT)
    report["checker_sha256"] = digest(Path(__file__))
    write(args.out, report)
    print(len(report["browser"]["visits"]), sum(row["bytes"] for row in report["browser"]["saved"]))
