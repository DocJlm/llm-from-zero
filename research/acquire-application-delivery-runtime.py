"""Save official interface documents for scoped reading, without marking them read."""
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT = Path(".references/application-delivery/runtime")
MANIFEST = Path("research/manifests/application-delivery-runtime-acquisition.json")
SOURCES = [
    ("setuptools-data", "https://setuptools.pypa.io/en/stable/userguide/datafiles.html", "article", "id", "furo-main-content"),
    ("setuptools-pyproject", "https://setuptools.pypa.io/en/stable/userguide/pyproject_config.html", "article", "id", "furo-main-content"),
    ("python-resources", "https://docs.python.org/3.13/library/importlib.resources.html", "div", "role", "main"),
    ("vite7-build", "https://v7.vite.dev/guide/build", "div", "class", "vp-doc"),
    ("pypa-build", "https://build.pypa.io/en/stable/", "article", "id", "furo-main-content"),
    ("setuptools-pypi", "https://pypi.org/pypi/setuptools/84.0.0/json", None, None, None),
]
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
BLOCK = {"p", "div", "section", "article", "main", "h1", "h2", "h3", "h4", "h5", "h6", "li", "ul", "ol", "pre", "blockquote", "table", "tr", "dt", "dd"}


class Extract(HTMLParser):
    def __init__(self, tag, attribute, value):
        super().__init__(convert_charrefs=True)
        self.selector = tag, attribute, value
        self.depth = 0
        self.skip = 0
        self.matches = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        expected_tag, attribute, value = self.selector
        hit = tag == expected_tag and (
            value in attrs.get(attribute, "").split()
            if attribute == "class" else attrs.get(attribute) == value
        )
        if not self.depth:
            if not hit:
                return
            self.depth = 1
            self.matches += 1
        elif tag not in VOID:
            self.depth += 1
        if self.skip or tag in {"script", "style", "nav", "footer", "button"}:
            if tag not in VOID:
                self.skip += 1
            return
        if tag in BLOCK or tag in {"br", "hr"}:
            self.parts.append("\n")
        if tag in {"td", "th"}:
            self.parts.append(" | ")
        if tag == "img":
            self.parts.append("[IMAGE: " + attrs.get("alt", "") + "]\n")

    def handle_endtag(self, tag):
        if not self.depth:
            return
        if self.skip:
            self.skip -= 1
        elif tag in BLOCK:
            self.parts.append("\n")
        if tag not in VOID:
            self.depth -= 1

    def handle_data(self, data):
        if self.depth and not self.skip:
            self.parts.append(data)


def identity(path):
    data = path.read_bytes()
    return {"path": path.as_posix(), "bytes": len(data), "sha256": sha256(data).hexdigest()}


def main():
    assert not MANIFEST.exists(), "Keep previous acquisition evidence; choose a new manifest for a new fetch."
    ROOT.mkdir(parents=True, exist_ok=True)
    rows = []
    for key, url, tag, attribute, value in SOURCES:
        target = ROOT / (key + (".html" if tag else ".json"))
        assert not target.exists(), target
        row = {"id": key, "requested_url": url, "retrieved_utc": datetime.now(timezone.utc).isoformat(),
               "reading_status": "acquired_not_read"}
        try:
            request = Request(url, headers={"User-Agent": "llm-from-zero-source-research/1.0"})
            with urlopen(request, timeout=25) as response:
                data = response.read()
                row["final_url"] = response.url
                row["http_status"] = response.status
                row["content_type"] = response.headers.get("Content-Type")
            target.write_bytes(data)
            row["original"] = identity(target)
            if tag:
                parser = Extract(tag, attribute, value)
                parser.feed(data.decode("utf-8"))
                row["extraction_selector"] = [tag, attribute, value]
                row["container_matches"] = parser.matches
                assert parser.matches == 1 and parser.depth == 0, (key, parser.matches, parser.depth)
                text = "\n".join(line.rstrip() for line in "".join(parser.parts).splitlines())
                text = re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", text).strip() + "\n"
                out = ROOT / (key + ".txt")
                assert not out.exists(), out
                out.write_bytes(text.encode("utf-8"))
                row["extracted"] = identity(out) | {"lines": len(text.splitlines())}
            else:
                metadata = json.loads(data)
                row["metadata_only"] = {"name": metadata["info"]["name"], "version": metadata["info"]["version"],
                                        "requires_python": metadata["info"]["requires_python"]}
            row["acquisition_status"] = "saved"
        except Exception as error:
            row["acquisition_status"] = "failed_or_extraction_incomplete"
            row["error"] = type(error).__name__ + ": " + str(error)
        rows.append(row)
        MANIFEST.write_bytes((json.dumps({"date": "2026-10-06", "sources": rows,
            "execution": "HTTP retrieval and HTML parsing only; no SDK, model or application execution.",
            "not_read_automatically": True}, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        print(json.dumps(row, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
