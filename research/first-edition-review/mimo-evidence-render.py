"""Verify the three new articles against the actual production build and ZIP."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

anchors = import_module("reading-position-render")
review = anchors.review
exercise = import_module("kimi-sparse").exercise
stem = "mimo-evidence"


def main():
    build, tests, index, pack = [read(HERE / f"{stem}-{suffix}.json") for suffix in ("build","test","index","pack")]
    assert build["commit"] == tests["commit"] and build["exit"] == tests["exit"] == tests["fail"] == tests["skipped"] == 0
    assert tests["pass"] >= 618 and index["priorChecks"] + len(index["hits"]) == 490
    site = review.verify_site(anchors.dist)
    counts = site["checks"]["kinds"]
    assert counts["model"] == 89 and counts["paper"] == 132 and counts["lab"] == 103 and counts["course"] == 180
    math, search, archives = map(read, (review.MATH,review.SEARCH,review.ARCHIVE))
    assert math["pages"] == 512 and search["indexedArticles"] == 505 and search["indexedNavigation"] == 7
    assert index["asset"] == search["asset"] and not archives["missing"]
    assert all(index["asset"][k] == v for k,v in site["search"].items())
    targets = anchors.verify_index(search["asset"],math,search["asset"]["documents"])
    assert not targets["missing"] and not targets["multiple"]
    entry, = [r for r in archives["files"] if r["path"].endswith("/"+pack["archive"])]
    assert entry["sha256"] == pack["sha256"] and entry["bytes"] == pack["bytes"]
    receipt = read(HERE / f"{stem}-browser.json")
    assert receipt["commit"] == build["commit"] and receipt["script"] == digest(HERE / f"{stem}.js")
    browser = receipt["result"]
    assert len(browser["runs"]) == 3 and not browser["errors"]
    for run in browser["runs"]:
        assert run["download"] == {k:pack[k] for k in ("bytes","sha256")}
        assert [len(v["questions"]) for v in run["visits"]] == [2,2,1]
    evidence = [Path(__file__), HERE / f"{stem}.js", review.SEARCH, review.MATH, review.ARCHIVE,
                *(HERE / f"{stem}-{suffix}.json" for suffix in ("build","test","index","pack","browser"))]
    result = dict(commit=build["commit"], site=site, tests=tests["pass"], queries=490, targets=targets,
                  math={k:v for k,v in math.items() if k!="files"}, archives=archives["archives"],
                  browser=browser, evidence={p.relative_to(ROOT).as_posix():digest(p) for p in evidence})
    write(HERE / f"{stem}-render.json", result)
    print(result["commit"], result["queries"], result["targets"]["documents"], result["math"], result["archives"])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--browser":
        script = HERE / f"{stem}.js"
        build = read(HERE / f"{stem}-build.json")
        assert build["exit"] == 0
        result = exercise(sys.argv[2], script)
        write(HERE / f"{stem}-browser.json", dict(commit=build["commit"], script=digest(script), result=result))
    else:
        main()
