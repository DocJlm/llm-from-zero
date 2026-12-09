"""Audit the built Chinese site and the evidence belonging to the new search format."""
from importlib import import_module
import json
from pathlib import Path
from statistics import median
import subprocess

from part17_reader_zip import ROOT, HERE, digest, read, write

review = import_module("pages-rehearsal-verify")
render = import_module("reading-position-render")
stem = "search-postings-"


def times(data):
    result = {}
    for label in ["first","reopen","change"]:
        steps = [step for r in data["runs"] for step in r["steps"] if step["operation"]==label]
        result[label]=dict(ms=[s["hitMs"] for s in steps],
                           median_ms=median(s["hitMs"] for s in steps),
                           longest_tasks_ms=[max(s["longTasks"],default=0) for s in steps])
    resources = [r["resources"][0] for r in data["runs"]]
    result["body_bytes"]=[r["encoded"] for r in resources]
    result["resource_ms"]=[r["durationMs"] for r in resources]
    return result


def main():
    files={k:HERE/(stem+k+".json") for k in
           ("before","after","test","build","index-before","index-after","limited")}
    data={k:read(p) for k,p in files.items()}
    test,build=data["test"],data["build"]
    assert build["exit"]==test["exit"]==test["fail"]==test["skipped"]==0 and test["pass"]==590
    assert data["before"]["commit"]==read(HERE/"reading-position-build.json")["commit"]
    for name in ("test","after","limited"):
        assert data[name]["commit"]==build["commit"]
    for phase in ("before","after"):
        r=data[phase]
        checks=data["index-"+phase]
        assert checks["checker"]==digest(HERE/"search-postings-index.mjs")
        assert r["script"]==digest(HERE/"local-search-baseline-20261209.js")
        assert r["asset"]==checks["asset"] and len(r["runs"])==4
        assert checks["terms"]==197485 and checks["queries"]==len(checks["checks"])==152
        assert all(not run["errors"] and len(run["resources"])==1 for run in r["runs"])
    slower=data["limited"]
    assert digest(HERE/"search-postings-limited.js")==slower["script"]
    for name,h in slower["shots"].items():
        assert digest(ROOT/"output/playwright/search-postings"/name)==h
    dist=review.deploy.NORMAL
    site=review.verify_site(dist)
    old=read(HERE/"reading-position-render.json")
    assert site["checks"]==old["site"]["checks"]
    asset=read(review.SEARCH)["asset"]
    assert asset==data["after"]["asset"] and asset["name"]==slower["resource"]["file"]
    assert all(asset[k]==v for k,v in site["search"].items())
    math=read(review.MATH)
    index=render.verify_index(asset,math)
    assert index==old["search"] and not index["multiple"]
    assert {k:v for k,v in math.items() if k!="files"}==old["math"]
    archive=read(review.ARCHIVE)
    base="33aed795e3f8af5fd25ae711384325d9e28cdcc7"
    assert archive==json.loads(subprocess.check_output(["git","show",base+":"+review.ARCHIVE.relative_to(ROOT).as_posix()],cwd=ROOT))
    return dict(commit=build["commit"],test_count=test["pass"],site=site,index=index,math=old["math"],
                downloads=old["downloads"],compared_to=base,before=times(data["before"]),after=times(data["after"]),
                limited_ms=slower["totalMs"],evidence={p.name:digest(p) for p in
                [*files.values(),review.SEARCH,review.MATH,review.ARCHIVE,Path(__file__)]},
                scope="本地普通构建。longest_tasks_ms 的零表示该时段没有观察到浏览器上报的长任务。限速另测，不能推断线上速度。")


if __name__=="__main__":
    assert __debug__
    result=main()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["before"],result["after"],result["limited_ms"])
