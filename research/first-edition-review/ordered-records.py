"""Verify the published-format local Python lesson and its reproducible examples."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

STEM = "ordered-records"
anchors = import_module("reading-position-render")
review = anchors.review


def verify(cli, stem=STEM):
    course = ROOT / "docs/zh-cn/course/02-computer-python"
    functions = course / "functions-and-dictionaries.md"
    if stem == STEM:
        previous = "output-head-count"
        pages = [functions]
        added_sources = added_targets = 1
        expected = [(q, "functions-and-dictionaries#ordered-record-ids")
                    for q in ("保留第一次出现的位置", "为什么周二也多了一道")]
    elif stem == "function-log":
        previous = "ordered-records"
        pages = [functions, course / "exceptions-and-debugging.md"]
        added_sources, added_targets = 4, 2
        expected = [
            ("同一组题数再算一次", "functions-and-dictionaries#repeat-calculation"),
            ("还算纯函数吗", "functions-and-dictionaries#repeat-calculation"),
            ("空报告出在哪一步", "exceptions-and-debugging#empty-report-log"),
            ("只想看值得留意的事件", "exceptions-and-debugging#empty-report-log"),
        ]
    elif stem == "reader-inputs":
        previous = "function-log"
        pages = [course / "text-files-and-json.md", course / "notebooks-and-scripts.md"]
        added_sources = added_targets = 1
        expected = [
            ("这道题有参考答案吗", "text-files-and-json#missing-answer"),
            ("多算多少条参考答案", "text-files-and-json#missing-answer"),
            ("下载本节的 Notebook 实验包", "notebooks-and-scripts#打开本书的配套文件"),
        ]
    else:
        raise ValueError(stem)
    files = [HERE / (stem + suffix + ".json") for suffix in ("-build", "-test", "-index")]
    build, tests, index = map(read, files)
    before = read(HERE / (previous + "-render.json"))
    assert build["commit"] == tests["commit"] and tests["pass"] == 618
    assert build["exit"] == tests["exit"] == tests["fail"] == tests["skipped"] == 0
    queries = index["priorChecks"] + len(index["hits"])
    assert queries == before["queries"] + len(expected) and index["checker"] == digest(HERE / "split-ties-index.mjs")
    hits = index["hits"][-len(expected):]
    for hit, (query, anchor) in zip(hits, expected, strict=True):
        assert hit["q"] == query and hit["id"].endswith("/" + anchor) and 1 <= hit["rank"] <= 16
    site = review.verify_site(anchors.dist)
    assert site["checks"]["checked"]["source_entries"] == before["site"]["checks"]["checked"]["source_entries"] + added_sources
    assert index["asset"] == read(review.SEARCH)["asset"]
    assert all(index["asset"][k] == v for k, v in site["search"].items())
    math = read(review.MATH)
    assert {k: v for k, v in math.items() if k != "files"} == before["math"]
    targets = anchors.verify_index(index["asset"], math, before["targets"]["documents"] + added_targets)
    assert not targets["missing"] and not targets["multiple"]
    archive_path = review.ARCHIVE.relative_to(ROOT).as_posix()
    if stem == "reader-inputs":
        from hashlib import sha256
        old_raw = subprocess.check_output(["git", "show", before["commit"] + ":" + archive_path], cwd=ROOT)
        assert sha256(old_raw).hexdigest() == before["evidence"][archive_path]
        catalog = read(review.ARCHIVE)
        added = "labs/notebook-state/notebook-state.zip"
        assert [r for r in catalog["files"] if r["path"] != added] == json.loads(old_raw)["files"]
        [download] = [r for r in catalog["files"] if r["path"] == added]
        assert catalog["archives"] == before["downloads"] + 1 and not catalog["missing"]
        assert download["from_pages"] == ["zh-cn/course/02-computer-python/notebooks-and-scripts.html"]
        assert download["sha256"] == digest(ROOT / "docs/public" / added)
        files.extend([ROOT / "docs/public" / added, HERE / "notebook-state-pack.json",
                      HERE / "notebook-state-pack.py", HERE / "part02-labs.py",
                      ROOT / "research/reading/leedl-qa-labels-20261210.json",
                      ROOT / "research/reading/leedl-qa-labels-20261210.py"])
    else:
        assert digest(review.ARCHIVE) == before["evidence"][archive_path]
    source = HERE / (stem + "-source.py")
    counted = json.loads(subprocess.check_output([sys.executable, "-B", "-X", "utf8", str(source)]))
    assert counted == read(source.with_suffix(".json"))
    ui = import_module("kimi-sparse").exercise(cli, HERE / (stem + ".js"))
    assert [r["width"] for r in ui["runs"]] == [320, 390, 1280] and not ui["errors"]
    if stem == "reader-inputs":
        assert all(r["download"]["sha256"] == counted["pack"] and r["download"]["bytes"] == counted["bytes"]
                   for r in ui["runs"])
    files.extend([Path(__file__), HERE / (stem + ".js"), HERE / "kimi-sparse.py", HERE / "split-ties-index.mjs",
                  HERE / "search-status-build.py", review.prod.CATALOG, review.SEARCH, review.MATH, review.ARCHIVE,
                  source, source.with_suffix(".json"), *pages])
    return dict(commit=build["commit"], baseline=before["commit"], tests=tests["pass"], queries=queries, hits=hits,
                parts=index["parts"], targets=targets, site=site, math=before["math"], downloads=read(review.ARCHIVE)["archives"],
                browser=ui, evidence={p.relative_to(ROOT).as_posix():digest(p) for p in files})


if __name__ == "__main__":
    assert __debug__
    chosen = sys.argv[2] if len(sys.argv) > 2 else STEM
    result = verify(sys.argv[1], chosen)
    write(HERE / (chosen + "-render.json"), result)
    print(result["queries"], len(result["browser"]["runs"]), result["hits"])
