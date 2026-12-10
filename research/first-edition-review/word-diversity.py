"""Bind the published HTML, frozen searches, numeric exercise and browser run to the same local build."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

anchors = import_module("reading-position-render")
review = anchors.review
STEM = "word-diversity"


def verify(cli):
    inputs = [HERE / (STEM + suffix + ".json") for suffix in ("-build", "-test", "-index")]
    build, tests, index = map(read, inputs)
    previous = read(HERE / "paper-titles-render.json")
    assert build["commit"] == tests["commit"] and tests["pass"] == 618
    assert build["exit"] == tests["exit"] == tests["skipped"] == tests["fail"] == 0
    assert index["checker"] == digest(HERE / "split-ties-index.mjs")
    queries = index["priorChecks"] + len(index["hits"])
    assert queries == previous["queries"] + 2
    hits = index["hits"][-2:]
    assert [h["q"] for h in hits] == ["用词有多少变化","把第三条再收录一次"]
    assert all(h["id"].endswith("/sampling#count-distinct-words") and 1 <= h["rank"] <= 16 for h in hits)

    site = review.verify_site(anchors.dist)
    assert site["checks"]["checked"]["source_entries"] == previous["site"]["checks"]["checked"]["source_entries"] + 2
    assert index["asset"] == read(review.SEARCH)["asset"]
    assert all(index["asset"][k] == v for k,v in site["search"].items())
    math = read(review.MATH)
    expected_math = dict(previous["math"])
    expected_math["formulas"] -= 1  # The four probabilities now use wrapping text.
    # T=0.5 squares each probability and then normalizes over the four candidates.
    weights = [p*p for p in (0.5, 0.25, 0.15, 0.1)]
    values = [f"{p/sum(weights):.6f}" for p in weights]
    passage = (anchors.dist / "zh-cn/course/05-text-language/sampling.html").read_text("utf8")
    assert "、".join(values[:3]) + " 和 " + values[3] in passage
    assert {k:v for k,v in math.items() if k != "files"} == expected_math
    targets = anchors.verify_index(index["asset"],math,previous["targets"]["documents"] + 1)
    assert not targets["missing"] and not targets["multiple"]
    assert digest(review.ARCHIVE) == previous["evidence"][review.ARCHIVE.relative_to(ROOT).as_posix()]

    counts = ROOT / "research/reading/word-diversity-20261210.py"
    assert json.loads(subprocess.check_output([sys.executable,"-B","-X","utf8",str(counts)])) == read(counts.with_suffix(".json"))
    ui = import_module("kimi-sparse").exercise(cli,HERE / (STEM + ".js"))
    assert [r["width"] for r in ui["runs"]] == [320,390,1280] and not ui["errors"]
    files = [*inputs, Path(__file__), HERE / (STEM + ".js"), HERE / "kimi-sparse.py", HERE / "split-ties-index.mjs",
             HERE / "search-status-build.py", review.SEARCH, review.MATH, review.ARCHIVE, review.prod.CATALOG,
             counts, counts.with_suffix(".json"), counts.with_suffix(".md"), ROOT / "research/manifests/word-diversity-20261210.json",
             ROOT / "docs/zh-cn/course/05-text-language/sampling.md"]
    return dict(commit=build["commit"], baseline=previous["commit"], tests=tests["pass"], queries=queries, hits=hits,
                site=site, parts=index["parts"], targets=targets, math=expected_math, downloads=read(review.ARCHIVE)["archives"],
                browser=ui, evidence={p.relative_to(ROOT).as_posix():digest(p) for p in files})


if __name__ == "__main__":
    assert __debug__
    result = verify(sys.argv[1])
    write(HERE / (STEM + "-render.json"),result)
    print(result["queries"],result["hits"],len(result["browser"]["runs"]))
