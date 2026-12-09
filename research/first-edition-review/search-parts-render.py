"""Reconcile one ordinary build with its browser, HTTP and local file checks."""
from importlib import import_module
import json
from pathlib import Path
from statistics import median
import subprocess

from part17_reader_zip import ROOT, HERE, read, write, digest

post = import_module("search-postings-render")
review = post.review
previous = "5c6373b8f13836b6ede54aa921549066c0d546f4"


def times(data, split):
    summary = post.times(data)
    summary["module_ms"] = summary.pop("resource_ms")
    summary["module_bytes"] = summary.pop("body_bytes")
    runs = data["runs"]
    assert len(runs) == 4 and all(not r["errors"] and len(r["steps"]) == 6 for r in runs)
    for label, initial in (("new_change", True), ("seen_change", False)):
        values = [s["hitMs"] for r in runs for s in r["steps"]
                  if s["operation"] == "change" and (s["cycle"] == 0) == initial]
        assert len(values) == (4 if initial else 8)
        summary[label] = dict(ms=values, median_ms=median(values))
    for key in ("first_bytes", "both_bytes"):
        summary[key] = [r[key] for r in runs] if split else summary["module_bytes"]
    return summary


def verify():
    records = {k: HERE / ("search-parts-" + k + ".json") for k in
               ("test", "build", "index", "plan", "compare", "states", "race", "timing")}
    data = {k: read(p) for k,p in records.items()}
    test, build, index = data["test"], data["build"], data["index"]
    assert all(data[k]["commit"] == build["commit"] for k in ("test","states","race","timing"))
    assert test["exit"] == build["exit"] == test["fail"] == test["skipped"] == 0 and test["pass"] == 597
    asset = read(review.SEARCH)["asset"]
    assert all(data[k]["asset"] == asset for k in ("states","race","timing","index"))
    before = read(HERE/"search-status-render.json")
    base = read(HERE/"search-status-timing.json")
    older = read(HERE/"search-status.json")["limited"]
    plan, compare = data["plan"], data["compare"]
    assert compare["before"] == plan["input"] == base["asset"] and compare["after"] == asset
    assert compare["changed_hit_counts"] == 0
    assert compare["common_probes"] == plan["query_count"] == index["fixed"] == before["queries"]
    assert compare["terms"] == plan["terms"] == index["terms"] == before["terms"]
    assert index["probes"] == len(index["checks"]) == len({r["query"] for r in index["checks"]})
    assert index["fromQueries"] == index["parts"] == len(index["resources"])
    assert sum(r["bytes"] for r in index["resources"]) + asset["bytes"] == index["allBytes"]
    for r in index["resources"]:
        assert digest(review.deploy.NORMAL / r["name"]) == r["sha256"]
    for k in ("plan","compare","index"):
        assert data[k]["script" if k == "plan" else "checker"] == digest(HERE/f"search-parts-{k}.mjs")
    assert data["timing"]["script"] == base["script"] == digest(HERE/"local-search-baseline-20261209.js")
    assert data["timing"]["driver"] == digest(HERE/"search-parts.py")
    limited, failure, race = data["states"]["limited"], data["states"]["failure"], data["race"]
    for run, kind in ((limited,"states"),(failure,"states"),(race,"race")):
        assert not run["errors"] and run["script"] == digest(HERE/f"search-parts-{kind}.js")
        for name, sha in run["shots"].items():
            assert digest(ROOT/"output/playwright/search-parts"/name) == sha
    assert limited["rule"] == older["rule"] and limited["requests"] == failure["aborted"] == 1
    assert all(r["noResults"] and r["value"] == "70" for r in (limited, failure))
    assert race["retained"] == limited["href"] == failure["href"] == older["href"]
    assert race["damaged"] == 1 and race["files"].count(race["broken"]) == 2
    assert limited["all_bytes"] == limited["resource"]["encoded"] + sum(r["encoded"] for r in limited["files"])
    site = review.verify_site(review.deploy.NORMAL)
    assert all(asset[k] == v for k,v in site["search"].items())
    assert all(site[k] == before["site"][k] for k in ("checks","sitemap_urls","extra_sitemap"))
    math = read(review.MATH)
    assert {k:v for k,v in math.items() if k != "files"} == before["math"]
    targets = post.render.verify_index(asset, math)
    assert targets == before["targets"] and not targets["multiple"]
    assert read(review.ARCHIVE) == json.loads(subprocess.check_output(
        ["git","show", previous+":"+review.ARCHIVE.relative_to(ROOT).as_posix()],cwd=ROOT))
    changed = compare["differences"]
    order = dict(changed_first=sum(d["firstChanged"] for d in changed),
                 changed_top16=sum(d["movedTop16"] > 0 for d in changed),
                 replaced_top16=sum(d["replacedTop16"] > 0 for d in changed),
                 changed_any_rank=sum(d["moved"] > 0 for d in changed),
                 max_score_delta=max((d["maxScoreDelta"] for d in changed), default=0))
    return dict(commit=build["commit"], compared_to=before["commit"], tests=test["pass"], site=site,
                targets=targets, math=before["math"], downloads=before["downloads"], terms=index["terms"],
                probes=index["probes"], parts=index["parts"], across_builds=order, before=times(base,False),
                after=times(data["timing"],True), limited_ms=[r["totalMs"] for r in (older, limited)],
                limited_bytes=[older["resource"]["encoded"],limited["all_bytes"]],
                evidence={p.name:digest(p) for p in [*records.values(),review.SEARCH,review.MATH,review.ARCHIVE,
                          HERE/"search-status-render.json",HERE/"search-status-timing.json",
                          HERE/"search-status.json",HERE/"search-status-index.json",Path(__file__)]},
                scope="本地普通构建。编码响应字节只统计索引模块与实际分组。跨构建比较固定查询，故障和限速为独立样本。页面锚点和 ZIP 为静态复核。")


if __name__ == "__main__":
    assert __debug__
    report = verify()
    write(Path(__file__).with_suffix(".json"),report)
    print(report["across_builds"], report["after"], report["limited_ms"], report["limited_bytes"])
