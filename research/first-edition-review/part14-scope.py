"""Bind the archived reader walk to today's chapters and replay the two finite scoring examples."""
import csv
from fractions import Fraction as F
from importlib import import_module
from io import StringIO
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from part17_reader_zip import HERE, ROOT, digest, read, write

reader = import_module("part14-reader-check")


def coverage(points, threshold, inclusive):
    kept = [y for p, y in points if (p >= threshold if inclusive else p > threshold)]
    return dict(count=len(kept), passed=sum(kept), coverage=str(F(len(kept), len(points))),
                error_among_kept=str(F(len(kept) - sum(kept), len(kept))) if kept else None)


def check():
    build = read(HERE / "part14-build.json")
    browser = read(HERE / "part14-browser.json")
    pages = []
    for file in sorted(reader.COURSE.glob("*.md")):
        raw = file.read_bytes()
        rel = file.relative_to(ROOT).as_posix()
        assert subprocess.check_output(["git", "show", build["commit"] + ":" + rel], cwd=ROOT) == raw
        number = int(re.search(rb"^order: (\d+)\r?$", raw, re.M)[1])
        visits = [v for v in browser["pages"] if v["number"] == number]
        assert {v["width"] for v in visits} == {390, 1280}
        pages.append(dict(order=number, source=rel, sha256=digest(file), prior_widths=[v["width"] for v in visits]))
    assert sorted(v["order"] for v in pages) == list(range(1401, 1413))
    archive = read(HERE / "part14-bundle.json")
    path = ROOT / archive["archive"]
    old = read(HERE / "part14-reader-check.json")
    assert old["archive_sha256"] == archive["sha256"] == digest(path)
    with TemporaryDirectory() as tmp:
        result = reader.run_reader(path, Path(tmp))
    examples = reader.check_chapters()
    assert result["sheet"] == old["reader"]["sheet"] and examples == old["chapter_examples"]
    group = result["sheet"]["tasks"]
    conditional = {k: F(v["effective"], v["complete"]) for k, v in group.items()}
    assert sum(conditional.values()) / len(conditional) == F(5, 18)
    total = result["sheet"]["total"]
    assert F(total["effective"], total["complete"]) == F(3, 11)
    text = (reader.COURSE / "calibrating-confidence.md").read_text(encoding="utf8")
    table, = re.findall(r"^\x60{3}csv\n(.*?)\n\x60{3}", text, re.M | re.S)
    points = [(F(row["p"]), int(row["y"])) for row in csv.DictReader(StringIO(table))]
    thresholds = [{"threshold": str(p), "at_least": coverage(points, p, True),
                   "above": coverage(points, p, False)} for p in sorted({p for p, _ in points})]
    edge, = [row for row in thresholds if row["threshold"] == "2/5"]
    assert edge["at_least"]["count"] == 6 and edge["above"]["count"] == 4
    assert edge["at_least"]["error_among_kept"] == "1/3" and edge["above"]["error_among_kept"] == "1/4"
    return dict(prior_build=build["commit"], pages=sorted(pages, key=lambda v: v["order"]), archive=digest(path),
                reader=result, chapter_examples=examples, conditional_micro="3/11", conditional_macro="5/18",
                threshold_cases=thresholds)


if __name__ == "__main__":
    evidence = check()
    write(HERE / "part14-scope.json", evidence)
    print(len(evidence["pages"]), evidence["reader"]["sheet"]["total"], evidence["chapter_examples"])
