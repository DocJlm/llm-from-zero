"""Check actual search anchors, built articles, local downloads and the two browser runs."""
from collections import Counter
from html import unescape
import importlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

from part17_reader_zip import ROOT, HERE, read, write, digest

review = importlib.import_module("pages-rehearsal-verify")
dist = review.deploy.NORMAL
prefix = "reading-position-"


def verify_index(asset, math, expected_documents=9130):
    idx = dist / "assets/chunks" / asset["name"]
    docs = review.sections(idx)
    assert len(docs) == len(set(docs)) == asset["documents"] == expected_documents
    paths = {review.prod.BASE + r["link"]: "zh-cn/" + r["slug"] for r in read(review.prod.CATALOG)}
    for path in (dist / "public/labs").rglob("*.html"):
        slug = path.relative_to(dist).with_suffix("").as_posix()
        paths[review.deploy.BASE + slug] = slug
    ids = {}
    hashes = {"zh-cn/"+r["slug"]:r["html_sha256"] for r in math["files"]}
    assert set(hashes) == {"zh-cn/" + r["slug"] for r in read(review.prod.CATALOG)}
    for route, slug in paths.items():
        path = dist / (slug + ".html")
        if slug in hashes:
            assert digest(path) == hashes[slug]
        ids[route] = Counter(unescape(v) for v in re.findall(r'\sid="([^"]+)"',path.read_text("utf8")))
    missing, multiple = [], []
    count = Counter()
    for doc in docs:
        route, _, anchor = doc.partition("#")
        assert route in ids and anchor, doc
        count[route] += 1
        matches = ids[route][anchor] or ids[route][unquote(anchor)]
        if matches == 0:
            missing.append(doc)
        if matches > 1:
            multiple.append(doc)
    assert set(paths) == set(count)
    assert not missing, (len(missing), missing[:8])
    return dict(documents=len(docs), routes=len(count), missing=missing, multiple=multiple,
                auxiliary={k:n for k,n in count.items() if "/public/labs/" in k})


def main():
    files = {name: HERE / (prefix + name + ".json") for name in
             ("before","after","build","test","load-before","load-after","controls")}
    runs = {key:read(path) for key,path in files.items()}
    build, tests = runs["build"], runs["test"]
    assert build["exit"] == tests["exit"] == tests["fail"] == tests["skipped"] == 0
    assert tests["pass"] == 586
    assert all(runs[k]["commit"] == build["commit"] for k in ("test","after","load-after","controls"))
    assert runs["before"]["commit"] == runs["load-before"]["commit"]
    assert runs["before"]["passed"] == 4 and runs["after"]["passed"] == 15
    for phase in ("before","after"):
        run = runs[phase]
        assert run["script"] == digest(HERE / "reading-position.js")
        assert runs["load-"+phase]["script"] == digest(HERE / "reading-position-load.js")
        for name,h in run["shots"].items():
            assert digest(ROOT / "output/playwright/reading-position" / name) == h
    for page,h in runs["after"]["pages"].items():
        assert digest(dist / ("zh-cn/" + page + ".html")) == h
    assert runs["controls"]["preferences"]["script"] == digest(HERE / "reading-position-preferences.js")
    assert runs["controls"]["progress"]["script"] == digest(HERE / "part13-progress.js")
    trace = runs["load-after"]
    assert trace["actions"]["fragment"] and trace["actions"]["manual"]
    assert abs(trace["start"]["top"] - trace["frames"][-1]["top"]) <= 2
    site = review.verify_site(dist)
    asset = read(review.SEARCH)["asset"]
    assert all(asset[k] == v for k,v in site["search"].items())
    math = read(review.MATH)
    assert (math["pages"],math["formulas"],math["display_formulas"]) == (509,20007,4166)
    index = verify_index(asset,math)
    archive = read(review.ARCHIVE)
    baseline = "adcb9c02dd7f587084d617fcd5559c8774884cf0"
    old = subprocess.check_output(["git","show",baseline+":"+review.ARCHIVE.relative_to(ROOT).as_posix()],cwd=ROOT)
    assert archive == json.loads(old) and archive["archives"] == 148 and not archive["missing"]
    return dict(commit=build["commit"], tests=tests["pass"], site=site, search=index,
                math={k:v for k,v in math.items() if k!="files"},
                download_baseline=baseline, downloads={k:v for k,v in archive.items() if k!="files"},
                max_delta={phase:max(c["delta"] for c in runs[phase]["checks"]) for phase in ("before","after")},
                evidence={p.name:digest(p) for p in [*files.values(),review.MATH,review.ARCHIVE,review.SEARCH,Path(__file__)]},
                scope="本地普通构建。比对本次下载检查和基线清单，定位搜索中的每个目标。公式仅查渲染标记，来源仅查记录和内链。")


if __name__ == "__main__":
    assert __debug__
    result = main()
    print(result["site"]["checks"]["body_local_links"], result["max_delta"], result["search"]["routes"],
          len(result["search"]["multiple"]), result["search"]["multiple"][:4])
    write(Path(__file__).with_suffix(".json"), result)
