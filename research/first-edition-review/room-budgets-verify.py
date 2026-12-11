"""Verify the committed experiment and the two site rehearsals without starting a service."""
import json
from pathlib import Path
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

NAME = "room-budgets"
COMMIT = "68b58f0b08bac5556fc2c3c023be8d7fb6dbfc7b"
LAB = ROOT/"labs/119-failure-evidence/output-budget"
sys.path.insert(0, str(LAB))
from inspect_pairs import inspect


def data(suffix):
    return read(HERE/f"{NAME}-{suffix}.json")


def verify():
    rows, summary = inspect()
    tests, build, stage = [data(k) for k in ("test","build","stage")]
    assert tests["commit"] == build["commit"] == stage["commit"] == stage["regular"] == COMMIT
    assert tests["pass"] == tests["tests"] == 618
    assert all(tests[k]==0 for k in ("fail","skipped","todo","cancelled","exit"))
    assert build["exit"] == stage["exit"] == 0 and not stage["uploaded"]
    assert stage["git_objects"]["docs"] == build["docs"] and stage["assets"] == 29
    earlier = read(HERE.parent/"reader-archive-audit-v1/production-downloads.json")
    current = data("downloads")
    earlier_paths = {r["path"]:r for r in earlier["files"]}
    paths = {r["path"]:r for r in current["files"]}
    path = "labs/room-budgets/room-budgets.zip"
    assert paths.keys() - earlier_paths.keys() == {path}
    assert all(paths[k]==v for k,v in earlier_paths.items())
    assert current["archives"] == 185 and not current["missing"]
    assert current["relative_references"] == earlier["relative_references"] + paths[path]["relative_references"]
    bundle = data("bundle")
    assert paths[path]["sha256"] == digest(ROOT/bundle["archive"]) == bundle["sha256"]
    assert paths[path]["archive_members"] == len(bundle["members"]) == 75
    assert data("ordinary-static") == data("staged-static")
    static = data("staged-static")
    assert static["links"]["build"] == COMMIT and static["links"]["page_count"]==546
    assert not static["links"]["mismatches"] and not static["links"]["unresolved_body_targets"]
    assert static["bundle"]==bundle["sha256"] and static["web"]==digest(ROOT/"docs/.vitepress/theme/data/room-budgets.json")
    assert rows==read(ROOT/"docs/.vitepress/theme/data/room-budgets.json")
    for mode in ("ordinary","staged"):
        lookup=data(mode+"-reader")
        assert lookup["build"]==COMMIT and lookup["script"]==digest(HERE/"room-budgets-reader.js")
        assert lookup["checker"]==digest(HERE/"room-budgets-review.py")
        assert lookup["offline"]["summary"]==summary and lookup["offline"]["sha256"]==bundle["sha256"]
        assert lookup["offline"]["failed_after_change"] and lookup["offline"]["restored"]
        assert [r["width"] for r in lookup["checks"]]==[320,390,1280] and not lookup["errors"]
        assert all(r["layouts"]==72 and r["inspected"]==48 for r in lookup["checks"])
    search = data("search")
    assert search["commit"]==COMMIT and search["total"]==search["identicalHitSets"]==670
    assert search["plan"]==digest(HERE/"room-budgets-search-cases.json")
    assert search["checker"]==digest(HERE/"paired-site-search.mjs")
    assert search["first16Identical"] + len(search["tiedOrderChanges"]) == search["total"]
    assert len(search["targets"])==4 and search["targets"][-1]["first"].endswith("#paired-output-budgets")
    scorer = data("scorer")
    assert scorer["checker"]==digest(HERE/"room-budgets-scorer.py")
    assert not scorer["planned_copy_example_present_before_generation"]
    assert scorer["after_generation"] == 384 and scorer["correctly_rejected_copied_tables"]==24
    return dict(commit=COMMIT,checker=digest(Path(__file__)), release_uploaded=stage["uploaded"],
                runs=2*len(rows), pre_controls=len(scorer["frozen_labels"]), post_controls=scorer["after_generation"],
                short_limits=summary["short_limits"], limits_to_full=summary["limits_to_full"],
                links=static["links"]["body_local_links"], formulas=static["assets"]["counts"]["formulas"],
                searches=search["total"], first16Identical=search["first16Identical"], archives=current["archives"],
                evidence={p.name:digest(p) for p in sorted(HERE.glob(NAME+"-*.json")) if p.name!=NAME+"-verified.json"})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    result=verify()
    path=HERE/(NAME+"-verified.json")
    if sys.argv[1:]==["--write"]:
        write(path,result)
    else:
        assert not sys.argv[1:] and result==read(path)
    result.pop("evidence")
    print(json.dumps(result,ensure_ascii=False))
