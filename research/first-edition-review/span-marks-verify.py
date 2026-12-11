"""Check the source, numeric claims, all rendered states, and both local editions."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

book = import_module("span-marks")
EXPECTED = "a88d6c090b646465d49b3bb224ad5e7aab64886a"


def check():
    def data(suffix):
        return read(book.report(suffix))

    normal, tests, stage, final = map(data, ("build","test","stage","staged"))
    assert normal["commit"] == tests["commit"] == stage["commit"] == stage["regular"] == final["commit"] == EXPECTED
    assert normal["exit"] == tests["exit"] == stage["exit"] == 0
    assert tests["pass"] == tests["tests"] == 618 and not any(tests[k] for k in ("fail","skipped","todo","cancelled"))
    assert not final["uploaded"] and not stage["uploaded"] and stage["manifest_sha256"] == final["manifest"]
    for path, oid in {**stage["git_objects"],"labs":normal["labs"]}.items():
        assert book.stage.git("rev-parse", EXPECTED+":"+path) == oid
    assert normal["docs"] == stage["git_objects"]["docs"]
    scope = data("cases")
    assert scope["script"] == digest(book.report("cases").with_suffix(".py"))
    assert scope["parent"] == digest(book.cases.base.RESULT)
    assert scope["counts"] == {"F1 = 2/3":2, "F1 = 2/4":4, "F1 = 4/5":2}
    for receipt in [book.cases.base.RESULT, ROOT/"research/reading/base-image-evidence-20261212.json"]:
        assert read(receipt)["script"] == digest(receipt.with_suffix(".py"))
    raw = read(book.cases.base.RESULT)
    assert raw["model_runs"] == 0 and raw["dev_label_self_comparison"]["f1"] == 1
    dev = scope["data"]
    assert dev == raw["counts"]["dev"]["counts"]
    assert dev["annotations"] == dev["forward_matched"]+dev["forward_lost"] == 26081
    assert dev["annotations"]-dev["nonoverlap_max"] == 3461
    assert dev["nonoverlap_max"]-dev["forward_matched"] == 227

    offsets = []
    for mode in ("ordinary","staged"):
        js, pos = data(mode+"-browser"), data(mode+"-positions")
        assert not js["errors"] and not pos["errors"] and js["commit"] == pos["commit"] == EXPECTED
        assert js["script"] == digest(HERE/"span-marks.js")
        assert js["component_sha256"] == digest(book.UI)
        assert js["cases_sha256"] == digest(book.cases.OUTPUT)
        assert len(js["screens"]) == 6
        book.inspect_states(js["runs"])
        assert pos["script"] == digest(HERE/"factuality-units-positions.js")
        assert len(pos["cases"]) == 8 and all(c["removed"] for c in pos["cases"])
        err = [r["delta"] for c in pos["cases"] for r in c["checks"] if r["sameText"]]
        assert len(err) == 16 and max(err) <= 2
        offsets.append(max(err))
    assert data("ordinary-browser")["runs"] == data("staged-browser")["runs"]
    widths = data("ordinary-width")
    assert widths == data("staged-width") and widths["commit"] == EXPECTED
    assert widths["checker"] == digest(HERE/"span-marks-width.py")
    assert widths["source"] == digest(HERE/"record-weights-ordinary-width.json")
    assert widths["revised"] == [book.LABEL,8] and widths["pages"] == 538
    for key,n in [("layout",3046),("inline",6818)]:
        assert widths[key]["totals"] == [dict(count=n,bad=[],largest=0)]
        assert widths[key]["view"] == 320 and widths[key]["content"] == 272
    cats = data("entries")["categories"]
    assert not data("entries")["without_panels"] and not data("entries")["literal_backticks"]
    assert sum(v["authored"] for v in cats.values()) == 2807
    assert data("sources") == final["source_links"] == read(HERE/"heading-return-sources.json")
    assert data("code")["commit"] == EXPECTED and sum(data("code")["placements"].values()) == 300
    assert data("routes") == read(HERE/"heading-return-routes.json") and not data("routes")["missing"]
    page = data("links")
    assert page == dict(read(HERE/"heading-return-links.json"),build=EXPECTED,body_local_links=12942,local_fragments=10072)
    assert page["body_local_links"] == final["body_links"] and page["local_fragments"] == final["fragments"]
    assert not page["unresolved_body_targets"] and not page["mismatches"]
    files = final["downloads"]
    archives = read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")
    assert archives["archives"] == files["checked_zip_targets"] == 184 and not archives["missing"]
    assert data("pagers")["commit"] == EXPECTED and final["forward"] == final["backward"] == 179 and final["boundaries"] == 16
    query, parts, ties = data("index"), data("pages"), data("ties")
    assert query["priorChecks"]+len(query["hits"]) == final["queries"] == parts["probes"] == ties["probes"] == 663
    assert query["hits"][-1] == dict(q="标准答案少了一处，为什么还能得满分？",
                                      id="/llm-from-zero/zh-cn/"+book.LABEL+"#nested-names",rank=1)
    assert query["terms"] == parts["terms"] and query["asset"]["documents"] == parts["documents"]
    for item, script in [(query,"split-ties-index"),(parts,"search-parts-pages"),(ties,"heading-return-ties")]:
        assert item["checker"] == digest(HERE/(script+".mjs"))
    assert ties["ordinary"] == digest(book.report("index")) and ties["staged"] == digest(book.report("pages"))
    assert final["ties_sha256"] == digest(book.report("ties")) and ties["negativeCases"] == 5
    assert ties["identicalTop16"] == final["identical_top16"] == sum(c["top16"] for c in parts["checks"])
    assert [c["query"] for c in ties["changes"]] == parts["changedTop16"] == final["changed_top16"]
    assert ties["identicalTop16"]+len(ties["changes"]) == parts["probes"]
    for record in ties["changes"]:
        moved = {r["from"]:r for r in record["moved"]}
        assert moved and set(moved) == {r["to"] for r in moved.values()}
        for row in moved.values():
            assert row["to"] != row["from"] and 1<=row["to"]<=16
            assert all(row[k] == moved[row["to"]][k] for k in ("original","staged"))
    return dict(commit=EXPECTED, checker=digest(Path(__file__)), uploaded=False,
                states=len(scope["cases"]), screens=6, return_error=offsets, queries=parts["probes"],
                document_ids_changed=parts["remapped"], changed_top16=parts["changedTop16"],
                terms=query["terms"], postings=parts["postings"], documents=parts["documents"],
                body_links=final["body_links"], fragments=final["fragments"],
                formulas=final["assets"]["counts"]["formulas"], zip_local=files["site_zip_targets"],
                external=files["assets"], site_bytes=stage["site_bytes"],
                files={p.name:digest(p) for p in sorted(HERE.glob("span-marks-*.json")) if p!=book.report("verified")})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=check()
    if sys.argv[1:]==["--write"]:
        write(book.report("verified"),report)
    else:
        assert not sys.argv[1:] and report==read(book.report("verified"))
    report.pop("files")
    print(report)
