"""Inspect the four production pages, click their download links and compare every returned ZIP."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import sys
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, digest, read, write


def verify(cli):
    bundle = read(HERE / "part07-bundle.json")
    script = HERE / "part07-reader-browser.js"
    visits = import_module("kimi-sparse").exercise(cli, script)
    expected = {(w, p.stem) for w in (390, 1280) for p in (ROOT / "docs/zh-cn/course/07-first-training").glob("*.md")}
    assert {(row["width"], row["page"]) for row in visits["visits"]} == expected
    assert len(visits["visits"]) == 8 and not visits["errors"]
    for row in visits["visits"]:
        path = ROOT / row.pop("filename")
        assert row["suggested"] == "first-training.zip"
        assert path.stat().st_size == bundle["bytes"] and digest(path) == bundle["sha256"]
    dist = ROOT / "docs/.vitepress/dist"
    assert digest(dist / "labs/first-training/first-training.zip") == bundle["sha256"]
    chapter_files = {}
    for _, slug in sorted(expected):
        if slug in chapter_files:
            continue
        rel = f"zh-cn/course/07-first-training/{slug}"
        with urlopen("http://127.0.0.1:4270/llm-from-zero/" + rel, timeout=20) as response:
            html = response.read()
            assert response.status == 200 and b"/llm-from-zero/labs/first-training/first-training.zip" in html
        assert html == (dist / (rel + ".html")).read_bytes()
        chapter_files[slug] = dict(source=digest(ROOT / "docs" / (rel + ".md")), html=sha256(html).hexdigest())
    result = dict(archive=bundle["sha256"], bytes=bundle["bytes"], visits=visits, chapters=chapter_files,
                  browser_script=digest(script))
    write(HERE / "part07-reader-site.json", result)
    print(len(expected), bundle["bytes"], result["archive"])


if __name__ == "__main__":
    verify(sys.argv[1])
