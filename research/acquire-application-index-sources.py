"""Freeze selected official source pages and a verified parser wheel; not a reading log."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".references/application-index-sources"
SOURCES = [
    ("commonmark-0.31.2", "https://spec.commonmark.org/0.31.2/"),
    ("gfm-spec", "https://github.github.com/gfm/"),
    ("unicode-tr29-49", "https://www.unicode.org/reports/tr29/tr29-49.html"),
    ("python-3.13-unicode", "https://docs.python.org/3.13/howto/unicode.html"),
    ("markdown-it-using", "https://markdown-it-py.readthedocs.io/en/latest/using.html"),
    ("markdown-it-py-4.2.0-metadata", "https://pypi.org/pypi/markdown-it-py/4.2.0/json"),
]


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
        if not self.hidden and tag in ("p", "div", "li", "pre", "tr", "section", "h1", "h2", "h3", "h4", "br"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden -= 1
        if not self.hidden and tag in ("p", "div", "li", "pre", "tr", "section", "h1", "h2", "h3", "h4", "br"):
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def fetch(key_url):
    key, url = key_url
    suffix = ".json" if url.endswith("/json") else ".whl" if url.endswith(".whl") else ".html"
    path = OUT / (key + suffix)
    if path.exists():
        raise FileExistsError(path)
    result = {"id": key, "url": url, "retrieved_utc": datetime.now(timezone.utc).isoformat(),
              "reading_status": "not_read_by_acquisition"}
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero-source-research/1.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
            result.update({"final_url": response.url, "status": response.status,
                           "content_type": response.headers.get("Content-Type")})
        with path.open("xb") as stream:
            stream.write(raw)
        result.update({"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
                       "sha256": hashlib.sha256(raw).hexdigest()})
        if "text/html" in result.get("content_type", ""):
            parser = VisibleText()
            parser.feed(raw.decode("utf-8"))
            # Retain blank lines and code indentation; extraction is a reading aid, not a source map.
            extracted = "".join(parser.parts)
            text_path = OUT / (key + ".txt")
            with text_path.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(extracted)
            result["text_path"] = text_path.relative_to(ROOT).as_posix()
            result["text_lines"] = len(extracted.splitlines())
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(fetch, SOURCES))
    metadata_path = OUT / "markdown-it-py-4.2.0-metadata.json"
    if metadata_path.exists():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        artifact = next(item for item in metadata["urls"] if item["filename"].endswith(".whl"))
        wheel = fetch(("markdown-it-py-4.2.0-wheel", artifact["url"]))
        if "error" not in wheel:
            raw = (ROOT / wheel["path"]).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == artifact["digests"]["sha256"]
            actual_path = OUT / artifact["filename"]
            # fetch's suffix is based on the generic page path; preserve the verified wheel under its real name.
            with actual_path.open("xb") as stream:
                stream.write(raw)
            wheel.update({"verified_pypi_sha256": True, "wheel_path": actual_path.relative_to(ROOT).as_posix()})
            destination = (OUT / "parser-source").resolve()
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                for item in archive.infolist():
                    target = (destination / item.filename).resolve()
                    if not target.is_relative_to(destination):
                        raise ValueError("archive path escapes destination")
                    if item.is_dir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with target.open("xb") as stream:
                            stream.write(archive.read(item))
            wheel["extracted_path"] = destination.relative_to(ROOT).as_posix()
        records.append(wheel)
    with (OUT / "acquisition.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(records, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps(records, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
