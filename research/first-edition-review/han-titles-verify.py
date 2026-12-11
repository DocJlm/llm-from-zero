"""Verify search coverage, the two built editions, and the original label exercise."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

current = import_module("han-titles")
book = current.book
report = current.report
git = current.stage.git


def audit():
    def data(name):
        return read(report(name))
    normal,test,stage,served = map(data,("build","test","stage","staged"))
    head = normal["commit"]
    assert test["commit"] == stage["commit"] == stage["regular"] == served["commit"] == head
    assert normal["exit"] == test["exit"] == stage["exit"] == 0
    assert test["pass"] == test["tests"] == 618 and not any(test[k] for k in ("skipped","cancelled","todo","fail"))
    assert not stage["uploaded"] and not served["uploaded"] and stage["manifest_sha256"] == served["manifest"]
    changes = git("diff","--name-only","a88d6c090",head,"--",*current.stage.base.INPUTS)
    assert set(changes.splitlines()) == {"docs/.vitepress/search-tokenizer.mjs","tests/chinese-search.test.mjs"}
    for path,oid in {**stage["git_objects"],"labs":normal["labs"]}.items():
        assert oid == git("rev-parse","3ccfec3a2:"+path) == git("rev-parse",head+":"+path)

    baseline=read(HERE/"span-marks-verified.json")
    assert all(digest(HERE/k)==v for k,v in baseline["files"].items())
    assert data("entries") == read(HERE/"span-marks-entries.json")
    assert data("routes") == read(HERE/"span-marks-routes.json")
    assert data("links") == dict(read(HERE/"span-marks-links.json"),build=head)
    assert data("links")["body_local_links"] == served["body_links"] and data("links")["local_fragments"] == served["fragments"]
    assert not data("links")["unresolved_body_targets"] and not data("links")["mismatches"]
    assert data("sources") == served["source_links"] == read(HERE/"span-marks-sources.json")
    assert data("code") == dict(read(HERE/"span-marks-code.json"),commit=head)
    assert data("pagers")["commit"] == head and served["forward"]==served["backward"]==179 and served["boundaries"]==16
    downloads=read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")
    assert not downloads["missing"] and downloads["archives"] == served["downloads"]["checked_zip_targets"] == 184

    diff=data("delta")
    assert diff["checker"]==digest(HERE/"han-titles-delta.mjs")
    assert diff["original"]==baseline["postings"] and diff["original"]+diff["added"]==diff["total"]
    assert diff["dropped"]==0 and diff["documents"]==baseline["documents"]==9457
    index,parts,ties=map(data,("index","pages","ties"))
    prior=data("prior")
    assert prior["checker"]==digest(HERE/"han-titles-prior.mjs")
    assert prior["before"]==diff["before"] and prior["after"]==diff["after"]
    assert prior["queries"]==baseline["queries"]==663 and not prior["lost"]
    old_targets=read(HERE/"span-marks-index.json")["hits"]
    assert index["hits"][:-3]==old_targets and prior["fixedRanks"]==len(old_targets)
    assert len(prior["expanded"])==9 and len(prior["first"])==5
    assert diff["after"]==index["source"] and diff["total"]==parts["postings"]
    assert diff["before"]==read(HERE/"span-marks-index.json")["source"]
    assert diff["newTerms"]==index["terms"]==parts["terms"]
    assert index["asset"]["documents"]==parts["documents"]==diff["documents"]
    assert parts["probes"]==served["queries"]==ties["probes"]==index["priorChecks"]+len(index["hits"])==666
    assert [[row["q"],row["id"].removeprefix("/llm-from-zero/zh-cn/")] for row in index["hits"][-3:]]==current.CHECKS
    assert all(row["rank"]==1 for row in index["hits"][-3:])
    for obj,name in [(index,"split-ties-index"),(parts,"search-parts-pages"),(ties,"heading-return-ties")]:
        assert obj["checker"]==digest(HERE/(name+".mjs"))
    assert ties["ordinary"]==digest(report("index")) and ties["staged"]==digest(report("pages"))
    assert served["ties_sha256"]==digest(report("ties"))
    assert ties["identicalTop16"]==served["identical_top16"]==sum(r["top16"] for r in parts["checks"])
    assert [r["query"] for r in ties["changes"]]==parts["changedTop16"]==served["changed_top16"]
    assert ties["identicalTop16"] + len(ties["changes"]) == parts["probes"] and ties["negativeCases"]==5
    for change in ties["changes"]:
        moved = {r["from"]:r for r in change["moved"]}
        assert moved and set(moved)=={r["to"] for r in moved.values()}
        for r in moved.values():
            assert 1<=r["to"]<=16 and r["to"]!=r["from"]
            assert all(r[k]==moved[r["to"]][k] for k in ("original","staged"))

    offsets=[]
    for mode in ("ordinary","staged"):
        targets=data(mode+"-targets")
        assert targets["checker"]==digest(HERE/"han-titles-targets.mjs")
        assert targets["commit"]==head and targets["phase"]==mode
        assert targets["asset"]==(index if mode=="ordinary" else parts)["asset"]["sha256"]
        assert targets["targets"]==diff["documents"] and targets["pages"]==549 and not targets["problems"]
        assert targets["ids"]==data("ordinary-targets")["ids"]
        old, new = [data(name+"-"+mode) for name in ("before","after")]
        assert old["checker"]==new["checker"]==digest(HERE/"han-titles-probe.mjs")
        assert old["commit"]==baseline["commit"] and new["commit"]==head
        assert old["cases"]==new["cases"]==data("before-ordinary")["cases"]
        assert old["source"]==(read(HERE/"span-marks-index.json")["source"] if mode=="ordinary" else
                               read(HERE/"span-marks-pages.json")["sourceSHA256"])
        assert new["source"]==(index["source"] if mode=="ordinary" else parts["sourceSHA256"])
        assert old["eligible"]==new["eligible"]==diff["eligible"]==4437
        assert old["missing"]==4388 and old["checks"][-1]["rank"]==0
        assert new["missing"]==0 and all(q["rank"]==1 for q in new["checks"])
        probe = data(mode+"-search")
        assert probe["script"]==digest(HERE/"han-titles.js") and probe["commit"]==head and not probe["errors"]
        assert len(probe["cases"])==9 and len(probe["images"])==3
        assert all(r["visible"] and r["focused"] and r["page"]==r["width"] for r in probe["cases"])
        ui = data(mode+"-browser")
        assert ui["commit"]==head and not ui["errors"] and ui["script"]==digest(HERE/"span-marks.js")
        assert ui["component_sha256"]==digest(book.UI) and ui["cases_sha256"]==digest(book.cases.OUTPUT)
        book.inspect_states(ui["runs"])
        pos = data(mode+"-positions")
        assert pos["commit"]==head and pos["script"]==digest(HERE/"factuality-units-positions.js") and not pos["errors"]
        assert len(pos["cases"])==8 and all(c["removed"] for c in pos["cases"])
        errors=[v["delta"] for c in pos["cases"] for v in c["checks"] if v["sameText"]]
        assert len(errors)==16 and max(errors)<=2
        offsets.append(max(errors))
        assert data(mode+"-width")==dict(read(HERE/f"span-marks-{mode}-width.json"),commit=head)
    return dict(commit=head, checker=digest(Path(__file__)), uploaded=False, changed_top16=parts["changedTop16"],
                targets=targets["targets"], search_pages=targets["pages"],
                probes=parts["probes"], titles=diff["eligible"], titles_changed=diff["revised"], postings_added=diff["added"],
                previous_first_changed=len(prior["first"]), old_hits_lost=prior["lost"],
                first=[data("after-"+m)["first"] for m in ("ordinary","staged")],
                top16=[data("after-"+m)["top"] for m in ("ordinary","staged")],
                missing=[data("after-"+m)["missing"] for m in ("ordinary","staged")],
                assets=served["downloads"]["assets"], site_bytes=stage["site_bytes"], max_return_delta=offsets,
                files={p.name:digest(p) for p in sorted(HERE.glob("han-titles-*.json")) if p!=report("verified")})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    evidence=audit()
    if sys.argv[1:]==["--write"]:
        write(report("verified"),evidence)
    else:
        assert not sys.argv[1:] and evidence==read(report("verified"))
    evidence.pop("files")
    print(evidence)
