"""Verify generated pages, examples, route index, math and current ZIP evidence."""
from importlib import import_module
import json
import subprocess
from part17_reader_zip import ROOT, HERE, read, write, digest

review = import_module("pages-rehearsal-verify")
lessons = import_module("part02-git-render")
BASE = "9c30f7456b4be720f6488e1029834ab50fa8cf15"


def main():
    stem = "part13-dock"
    build = read(HERE / (stem + "-build.json"))
    tests = read(HERE / (stem + "-test.json"))
    assert build["commit"] == tests["commit"]
    assert tests["fail"] == tests["skipped"] == tests["exit"] == build["exit"] == 0
    pages = {name: lessons.listings(path) for name, path in (
        ("python-install-environments", "python-install-environments"),
        ("model-service", "../13-inference-deployment/model-service"),
        ("benchmark", "../13-inference-deployment/benchmark"))}
    assert read(HERE / "part02-packages.json")["source"] == {
        "python-install-environments": pages["python-install-environments"]["source"]}
    site = review.verify_site(lessons.DIST)
    search = read(review.SEARCH)
    ids = review.sections(lessons.DIST / "assets/chunks" / site["search"]["name"])
    assert all(search["asset"][key] == value for key, value in site["search"].items())
    assert search["asset"]["documents"] == len(ids)
    for name, phrase in (("python-install-environments", "装好了包却找不到画牛的功能"),
                         ("model-service", "先用一台电脑试出三种结果")):
        sections = [i for i in ids if "/" + name + "#" in i]
        assert any(phrase in i for i in sections), sections
        pages[name]["sections"] = len(sections)
    math = read(review.MATH)
    for row in math["files"]:
        assert digest(lessons.DIST / "zh-cn" / (row["slug"] + ".html")) == row["html_sha256"]
    archive = read(review.ARCHIVE)
    prior = json.loads(subprocess.check_output(["git", "show", BASE + ":" +
                       review.ARCHIVE.relative_to(ROOT).as_posix()], cwd=ROOT))
    assert len(archive["files"]) == archive["archives"] == prior["archives"] and not archive["missing"]
    changes = []
    for a, b in zip(prior["files"], archive["files"], strict=True):
        assert a["path"] == b["path"] and a["from_pages"] == b["from_pages"]
        if a != b:
            changes.append(b["path"])
            assert read(HERE / "part13-bundle.json")["sha256"] == b["sha256"]
            assert b["archive_members"] == a["archive_members"] + 2
            for py in ("3.12.4", "3.13.7"):
                replay = read(HERE / ("part13-service-" + py + ".json"))
                assert replay["old_sha256"] == a["sha256"] and replay["new_sha256"] == b["sha256"]
    assert changes == ["labs/inference-experiments/inference-experiments.zip"]
    return dict(commit=build["commit"], site=site, tests=tests["pass"], pages=pages, search=len(ids),
                math={k: v for k, v in math.items() if k != "files"},
                downloads={k: v for k, v in archive.items() if k != "files"}, comparison=BASE, changed=changes,
                receipts={f.name: digest(f) for f in (review.SEARCH, review.MATH, review.ARCHIVE)},
                scope="仅本次普通构建与本机 HTTP。三页代码块忽略首尾空白。公式检查计标记和结构，不证推导。")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result = main()
    write(HERE / "part13-dock-render.json", result)
    print(result["site"]["checks"]["body_local_links"], result["search"], result["pages"])
