"""Walk the last three course parts in the production build and verify their linked reader archives."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
from html import unescape
from importlib import import_module
from pathlib import Path
import json
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, digest, read, write

BASE = "http://127.0.0.1:4270/llm-from-zero"
GUIDES = dict(zip(range(1701, 1711), (
    "research-question", "evidence-reading", "replication-target", "controlled-comparisons", "failure-evidence",
    "research-records", "small-lm-project", "capability-project", "assistant-research", "research-reporting",
), strict=True))
GUIDES.update({1617: "unified-multimodal", 1618: "multimodal-evidence-assistant"})
DOWNLOADS = {
    1514: {"course": "assistant-workbook/assistant-workbook.zip"},
    1618: {"guide": "evidence-transcripts/evidence-transcripts.zip"},
    1702: {"course": "116-evidence-reading/evidence-reading-v1.zip"},
    1710: {"guide": "claim-edits/claim-edits.zip"},
}
DIST = ROOT / "docs/.vitepress/dist"


def production_page(link):
    path = DIST / (link.lstrip("/") + ".html")
    blob = path.read_bytes()
    with urlopen(BASE + link, timeout=30) as response:
        assert response.status == 200 and response.read() == blob
    anchors = re.findall(r'<h1\b[^>]*\bid="([^"]+)"', blob.decode("utf8"))
    assert len(anchors) == 1, (link, anchors)
    return dict(heading=unescape(anchors[0]), html=digest(path), source=digest(ROOT / "docs" / (link.lstrip("/") + ".md")))


def archives(paths):
    tracked = {}
    for line in subprocess.check_output(["git", "ls-tree", "-rz", "HEAD", "--", "docs/public/labs"], cwd=ROOT).split(b"\0"):
        if line:
            meta, name = line.split(b"\t", 1)
            tracked[name.decode()] = meta.split()[2].decode()
    evidence = []
    for url in sorted(paths):
        rel = url.removeprefix("/llm-from-zero/")
        name = "docs/public/" + rel
        size = (ROOT / name).stat().st_size
        identity = sha1(f"blob {size}\0".encode())
        content = sha256()
        length = 0
        with urlopen(BASE + "/" + rel, timeout=90) as response:
            assert response.status == 200
            for chunk in iter(lambda: response.read(1024 * 1024), b""):
                identity.update(chunk)
                content.update(chunk)
                length += len(chunk)
        assert length == size and identity.hexdigest() == tracked[name]
        evidence.append(dict(path=rel, bytes=size, sha256=content.hexdigest(), git_blob=tracked[name]))
    return evidence


def check(cli, work):
    catalog = read(ROOT / "docs/.vitepress/theme/data/catalog.json")
    ordered = sorted((r for r in catalog if r["kind"] == "course" and 1500 < r["order"] < 1800), key=lambda r:r["order"])
    routes = [dict(order=r["order"], link=r["link"], next=ordered[i+1]["link"] if i+1 < len(ordered) else None)
              for i,r in enumerate(ordered)]
    assert [sum(r["order"]//100 == part for r in routes) for part in (15,16,17)] == [14,18,10]
    links = [r["link"] for r in routes] + ["/zh-cn/labs/" + g for g in GUIDES.values()]
    pages = {link: production_page(link) for link in links}
    anchors = {k:v["heading"] for k,v in pages.items()}
    work.mkdir(parents=True, exist_ok=True)
    browser = HERE / "parts15-17-reader.js"
    template = browser.read_text(encoding="utf8")
    def visit(task):
        part, width = task
        config = dict(routes=[r for r in routes if r["order"]//100==part], guides=GUIDES, width=width,
                      downloads=DOWNLOADS if width==390 else {}, search=part==17, directory=work.as_posix(), anchors=anchors)
        with TemporaryDirectory() as tmp:
            script = Path(tmp) / "read.js"
            script.write_bytes(template.replace("__CONFIG__", json.dumps(config,ensure_ascii=False)).encode())
            result = import_module("kimi-sparse").exercise(cli,script)
        print(part, width, len(result["visits"]), "pages", flush=True)
        return result
    tasks = [(p,w) for p in (15,16,17) for w in (320,390,1280)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        runs = list(pool.map(visit, tasks))
    def observations(width):
        result = {}
        for run in runs:
            if run["width"] != width:
                continue
            assert not run["errors"]
            for row in run["visits"]:
                assert row["pageWidth"] == width
                result[row["order"]] = (row["title"],row["archives"],row.get("guide",{}).get("archives",[]))
                if "guide" in row:
                    assert row["guide"]["pageWidth"] == width
        return result
    mobile = observations(390)
    assert mobile == observations(320) == observations(1280) and set(mobile) == {r["order"] for r in routes}
    assets = archives({p for _, direct, via in mobile.values() for p in direct + via})
    expected_downloads = sorted(v.split("/")[-1] for actions in DOWNLOADS.values() for v in actions.values())
    assert sorted(n for run in runs for n in run["files"]) == expected_downloads
    for actions in DOWNLOADS.values():
        for rel in actions.values():
            assert digest(work / rel.split("/")[-1]) == next(a["sha256"] for a in assets if a["path"] == "labs/"+rel)
    result = dict(tree=subprocess.check_output(["git","rev-parse","HEAD:docs"],cwd=ROOT).decode().strip(), pages=pages,
                  runs=runs, assets=assets, downloaded=expected_downloads, browser_script=digest(browser))
    write(HERE / "parts15-17-site.json", result)
    print(len(routes), len(GUIDES), len(assets), sum(a["bytes"] for a in assets), flush=True)


if __name__ == "__main__":
    check(sys.argv[1], Path(sys.argv[2]).resolve())
