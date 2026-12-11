"""Validate saved lab, build, browser, archive and search evidence without a preview server."""
from collections import Counter
from pathlib import Path
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

STEM = "rate-lines"
CHECK = HERE / "rate-lines-verified.json"


def path(key):
    return HERE / f"{STEM}-{key}.json"


def inspect():
    regular, tests, staged, search = [read(path(k)) for k in ["build", "test", "stage", "search"]]
    commit = regular["commit"]
    assert commit == staged["commit"] == staged["regular"] == tests["commit"] == search["commit"]
    assert regular["docs"] == staged["git_objects"]["docs"]
    assert regular["exit"] == staged["exit"] == tests["exit"] == 0
    assert tests["tests"] == tests["pass"] == 618
    assert not any(tests[k] for k in ("fail", "cancelled", "skipped", "todo"))
    assert not staged["uploaded"] and staged["assets"] == 29
    assert search["checker"] == digest(HERE/"rate-lines-search.mjs")
    assert search["prior"] == digest(HERE/"han-titles-pages.json")
    assert search["checked"] == search["identicalSets"] == 668
    assert search["first16Identical"] + len(search["tieOrderChanges"]) == search["checked"]
    assert len(search["added"]) == 2 and all(r["first"].endswith("#one-short") for r in search["added"])
    download_file = HERE.parent/"reader-archive-audit-v1/production-downloads.json"
    downloads = read(download_file)
    assert downloads["archives"] == len(downloads["files"]) == 184 and not downloads["missing"]
    name = "labs/first-four-labs/first-four-labs.zip"
    starter, = [r for r in downloads["files"] if r["path"] == name]
    assert starter["sha256"] == digest(ROOT/"docs/public"/name)
    cases = read(HERE/"one-short-cases.json")
    assert cases["checker"] == digest(HERE/"one-short-cases.py")
    assert cases["current_archive"]["bundle"] == starter["sha256"]
    assert read(path("ordinary-static")) == read(path("staged-static"))
    static = read(path("ordinary-static"))
    links = static["links"]
    assert links["build"] == commit and not links["unresolved_body_targets"] and not links["mismatches"]
    assert links["page_count"] == 546 and static["bundle"] == starter["sha256"]
    assert static["assets"]["counts"]["formulas"] == 20581
    offsets = []
    history = HERE/"record-weights-cases.json"
    by_count = Counter(str(r[5]) for r in read(history)["splits"])
    for edition in ("ordinary", "staged"):
        reader, positions = [read(path(edition+"-"+k)) for k in ("reader", "positions")]
        assert reader["build"] == positions["build"] == commit
        assert reader["runner"] == digest(HERE/"rate-lines.py")
        assert reader["script"] == digest(HERE/"rate-lines.js")
        assert positions["runner"] == digest(HERE/"rate-lines-positions.py")
        assert positions["template"] == digest(HERE/"factuality-units-positions.js")
        assert not reader["errors"] and not positions["errors"]
        assert reader["download"] == cases["current_archive"] and reader["download"]["lab_04_passed"] == 12
        assert reader["splits"] == dict(history=digest(history), states=110, met=by_count)
        assert [r["width"] for r in reader["results"]] == [320,390,1280]
        assert reader["results"][1]["states"] == 110
        for r in reader["results"]:
            assert r["start"] == "one-short"
            for key in ("labLayout", "lessonLayout"):
                assert [s["font"] for s in r[key]] == [16,19,22]
                assert all(s["page"] == r["width"] and s["overflow"] == 0 for s in r[key])
            assert all(s["lines"] == [1,1] for s in r["labLayout"])
        assert len(positions["cases"]) == 4
        for item in positions["cases"]:
            assert item["removed"] and len(item["checks"]) == 2
            assert all(row["sameText"] for row in item["checks"])
            offsets.extend(row["delta"] for row in item["checks"])
    assert len(offsets) == 16 and max(offsets) <= 2
    refs = [p for p in sorted(HERE.glob("rate-lines-*.json")) if p != CHECK]
    return dict(commit=commit, uploaded=False, checker=digest(Path(__file__)), links=links["body_local_links"],
                formulas=static["assets"]["counts"]["formulas"], search_cases=search["checked"],
                archive_record=digest(download_file), archives=downloads["archives"], splits_by_met_count=by_count,
                successful_returns=len(offsets), max_offset=max(offsets),
                receipts={p.name:digest(p) for p in refs})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    summary = inspect()
    if sys.argv[1:] == ["--write"]:
        write(CHECK, summary)
    else:
        assert not sys.argv[1:] and summary == read(CHECK)
    summary.pop("receipts")
    print(summary)
