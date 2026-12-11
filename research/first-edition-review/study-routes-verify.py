"""Check that the course routes, labels, search results, and both outputs agree."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import ROOT, HERE, read, write, digest

audit = import_module("study-routes-links")
# The first build preceded addition of the second output name in both search runners.
INITIAL_SEARCH = {"split-ties-index.mjs":"ca3796b182130ce4c86dcb58de66f67dd63bdd233320dbdb3e2cdda2f617a4eb","search-parts-pages.mjs":"a42e8796adf443dfe997eef39700fabba303bba0762cbe2ba23df480a2344a00"}


def check(name):
    original = name == "study-routes"
    def data(k):
        stem = "study-routes" if k in ("before", "passages", "examples") else name
        return read(HERE / (stem + "-" + k + ".json"))

    head = audit.EDIT if original else "4fcdd6a358256dbc39914e474360e1208d7cab56"
    build, tests, stage, served = map(data, ["build", "test", "stage", "staged"])
    assert head == build["commit"] == tests["commit"] == stage["commit"] == stage["regular"] == served["commit"]
    assert not stage["uploaded"] and not served["uploaded"]
    assert tests["tests"] == tests["pass"] == 618 and not any(tests[k] for k in ("fail","skipped","todo","cancelled"))
    assert build["exit"] == tests["exit"] == stage["exit"] == 0
    assert stage["manifest_sha256"] == served["manifest"]
    for path, oid in {**stage["git_objects"], "labs":build["labs"]}.items():
        assert audit.git("rev-parse", head + ":" + path) == oid
    before, current = data("before"), data("passages")
    assert current["previous_sha256"] == digest(audit.BEFORE) and before["commit"] == audit.BASE
    assert current["checker"] == digest(Path(audit.__file__)) and current["commit"] == audit.EDIT
    assert current["headings_sha256"] == before["headings_sha256"]
    assert current["edges"] == data("routes")["edges"] == 4018
    assert current["edges"] - before["edges"] == current["added"] == 208
    assert len(current["passages"]) == 140 and sum(current["revised_pages"].values()) == 120
    assert len(before["incoming"]) == 138 and len(before["outgoing"]) == 46
    assert not current["incoming"] and not current["outgoing"] and not data("routes")["missing"]
    assert current["from_course"] == dict(model=103, paper=145, lab=110)
    assert sum(len(v) == 2 for k,v in data("routes")["paths"].items()
               if k.split("/")[0] in ("labs", "models", "papers")) == 358
    assert audit.passages() == [{k:v for k,v in row.items() if k != "anchor"} for row in current["passages"]]
    catalog = digest(audit.prod.CATALOG)
    assert catalog == current["catalog"] == data("code")["catalog"] == data("sources")["catalog"] == data("routes")["catalog_sha256"]
    assert data("sources") == served["source_links"] == read(HERE / "record-weights-sources.json")
    assert data("code")["commit"] == head and sum(data("code")["placements"].values()) == 300
    html = data("links")
    assert html["build"] == head and html["page_count"] == 546
    assert not html["unresolved_body_targets"] and not html["mismatches"]
    old = read(HERE / "record-weights-links.json")
    assert html["body_local_links"] == served["body_links"] == old["body_local_links"] + 208
    assert html["local_fragments"] == served["fragments"] == old["local_fragments"] + 208
    assert data("pagers")["commit"] == head and served["forward"] == served["backward"] == 179 and served["boundaries"] == 16
    cats = data("entries")["categories"]
    assert sum(c["pages"] for c in cats.values()) == 538 and all(c["pages"] == c["with_panels"] for c in cats.values())
    assert sum(c["authored"] for c in cats.values()) == 2805
    assert not data("entries")["without_panels"] and not data("entries")["literal_backticks"]

    examples = data("examples")
    assert examples["script"] == digest(HERE / "study-routes-examples.py") and examples["commit"] == audit.EDIT
    assert all(digest(ROOT / "labs" / k) == v for k,v in examples["inputs"].items())
    assert examples["model_runs"] == 0 and examples["subsets"]["cases"] == 728
    assert examples["microbatch"]["rows"][1] == [2,6,"3"]
    assert [round(row[2]) for row in examples["z_loss"]["rows"][:2]] == [4,1]

    offsets = []
    live = data("ordinary-browser")
    for mode in ("ordinary","staged"):
        browser, pos = data(mode+"-browser"), data(mode+"-positions")
        assert not browser["errors"] and not pos["errors"] and browser["commit"] == pos["commit"] == head
        assert browser["script"] == digest(HERE / "study-routes.js")
        assert pos["script"] == digest(HERE / "factuality-units-positions.js")
        assert len(pos["cases"]) == 8 and all(c["removed"] for c in pos["cases"])
        errors = [r["delta"] for c in pos["cases"] for r in c["checks"] if r["sameText"]]
        assert len(errors) == 16 and max(errors) <= 2
        offsets.append(max(errors))
        assert browser["layout"] == live["layout"] == dict(view=320, content=272, pages=120, paragraphs=140,
            links=208, sizes=[dict(px=n, maxOverflow=0) for n in (16, 19, 22)])
        assert len(browser["cases"]) == 18
        for w in (320,390,1280):
            jumps = [r for r in browser["cases"] if r["width"] == w]
            assert len(jumps) == len({r["label"] for r in jumps}) == 6
            assert {r["action"] for r in jumps} == {"click","enter"}
            for r in jumps:
                assert r["back"] and r["visible"] and r["pageWidth"] <= w + 1
                assert any(item["slug"] == r["slug"] and [r["label"],r["target"],r["fragment"]] in item["links"]
                           for item in current["passages"])

    downloads = read(ROOT / "research/reader-archive-audit-v1/production-downloads.json")
    assert not downloads["missing"] and downloads["archives"] == 184 == served["downloads"]["checked_zip_targets"]
    index, pages = data("index"), data("pages")
    for obj, runner in [(index,"split-ties-index.mjs"), (pages,"search-parts-pages.mjs")]:
        assert obj["checker"] == (INITIAL_SEARCH[runner] if original else digest(HERE / runner))
    assert index["priorChecks"] + len(index["hits"]) == served["queries"] == pages["probes"] == 660
    assert [r["rank"] for r in index["hits"][-6:]] == [1]*6
    if original:
        assert not pages["changedTop16"]
    else:
        ties = data("ties")
        assert ties["checker"] == digest(HERE / "heading-return-ties.mjs")
        assert ties["commit"] == head and ties["probes"] == pages["probes"]
        assert ties["ordinary"] == digest(HERE / "heading-return-index.json")
        assert ties["staged"] == digest(HERE / "heading-return-pages.json")
        failure = data("initial-rank")
        assert failure["pages_sha256"] == ties["staged"] and failure["outcome"] == "AssertionError"
        assert failure["changed_top16"] == pages["changedTop16"] and failure["exact"] == ties["identicalTop16"]
        assert served["ties_sha256"] == digest(HERE / "heading-return-ties.json")
        assert served["changed_top16"] == pages["changedTop16"] == [v["query"] for v in ties["changes"]]
        assert served["identical_top16"] == ties["identicalTop16"] == sum(r["top16"] for r in pages["checks"])
        assert len(ties["changes"]) + ties["identicalTop16"] == ties["probes"]
        assert ties["negativeCases"] == 5
        for diff in ties["changes"]:
            moved = diff["moved"]
            switches = {r["from"]:r for r in moved}
            assert switches and set(switches) == {r["to"] for r in moved}
            for r in moved:
                assert r["from"] != r["to"] and 1 <= r["to"] <= 16
                assert all(r[k] == switches[r["to"]][k] for k in ("original","staged"))
        widths = data("ordinary-width")
        assert widths == data("staged-width") and widths["commit"] == head
        assert widths["checker"] == digest(HERE / "heading-return-width.py")
        assert widths["reference"] == digest(HERE / "record-weights-ordinary-width.json")
        for key, n in [("layout",3044), ("inline",6818)]:
            assert widths[key]["pages"] == 538 and widths[key]["matches_by_page"]
            assert widths[key]["totals"] == [dict(count=n, bad=[], largest=0)]
    assert index["terms"] == pages["terms"] and index["asset"]["documents"] == pages["documents"]
    jumps = data("jumps")
    assert jumps["commit"] == head and jumps["script"] == digest(HERE / "study-routes-jumps.js")
    assert jumps["checker"] == digest(HERE / "study-routes-jumps.py") and jumps["passages"] == digest(audit.AFTER)
    assert len(jumps["hits"]) == 208 and not jumps["wider_pages"] and not jumps["errors"]
    failed = [r["label"] for r in jumps["hidden"]]
    assert failed == (["另一张尺寸表","两版模板的对照","结束和截断的实验"] if original else [])
    for phase in (["before"] if original else ["ordinary","staged"]):
        delay = read(HERE / ("heading-return-" + phase + "-delay.json"))
        assert delay["template"] == digest(HERE / "heading-return-delay.js")
        assert delay["checker"] == digest(HERE / "heading-return-delay.py")
        assert delay["commit"] == head and len(delay["cases"]) == 6 and not delay["errors"]
        for r in delay["cases"]:
            assert r["delayed"] == 1 and r["initial"]["visible"] and r["after"]["loaded"]
            if r["action"] == "wait":
                assert r["after"]["visible"] == (not original)
            else:
                assert r["before"]["top"] < 0 and r["after"]["top"] < 0
    return dict(commit=head, displaced=failed, checker=digest(Path(__file__)), uploaded=False,
                pages=html["page_count"], articles=data("routes")["articles"], paragraphs=len(current["passages"]),
                added=current["added"], links=served["body_links"], fragments=served["fragments"],
                edges=current["edges"], direct=current["from_course"], formulas=served["assets"]["counts"]["formulas"],
                queries=pages["probes"], changed_top16=pages["changedTop16"], terms=pages["terms"],
                jumps_per_build=len(live["cases"]),
                max_return_error=offsets, zip_local=served["downloads"]["site_zip_targets"],
                external=served["downloads"]["assets"], site_bytes=stage["site_bytes"],
                files={p.name:digest(p) for p in sorted(HERE.glob(name+"-*.json")) if not p.name.endswith("-verified.json")})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable checks")
    assert not sys.argv[1:] or sys.argv[1:] in (["--write"], ["--first"])
    for stem in ["study-routes","heading-return"]:
        summary = check(stem)
        result = HERE / (stem + "-verified.json")
        if sys.argv[1:]:
            write(result, summary)
        else:
            assert summary == read(result)
        summary.pop("files")
        print(summary)
        if sys.argv[1:] == ["--first"]:
            break
