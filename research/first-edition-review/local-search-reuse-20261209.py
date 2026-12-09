"""Compare two builds using the same search dialog steps and frozen page targets."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import ROOT,HERE,read,write,digest

baseline=import_module("local-search-baseline-20261209")
library=import_module("minimax-readers-library")
prod=import_module("production-links-20261209")
STEM=Path(__file__).stem


def stats(report):
    return {k:[s["hitMs"] for r in report for s in r["steps"] if s["operation"]==k]
            for k in ("first","reopen","change")}


def main():
    build,tests,panels=[read(HERE/(STEM+"-"+name+".json")) for name in ("build","test","panels")]
    assert build["commit"]==tests["commit"]==panels["commit"]
    assert build["exit"]==tests["exit"]==tests["fail"]==tests["skipped"]==0 and tests["pass"]==561
    links=prod.check()
    links["build"]=build["commit"]
    old=read(HERE/"minimax-readers-links.json")["links"]
    assert links=={**old,"build":build["commit"]}
    assert panels["panels"]==501 and panels["panel_entries"]==2004
    before=read(baseline.SCRIPT.with_suffix(".json"))
    # Index builds can differ in file identity. Check each saved file independently.
    old_index=read(HERE/"local-search-baseline-20261209-index.json")
    index=read(ROOT/"research/proof-pages-v1/production-search.json")
    assert index=={**old_index,"asset":index["asset"]}
    assert old_index["asset"]["documents"]==index["asset"]["documents"]
    # Same scripts and action sequence. Keep transient files for each build separate.
    baseline.WORK=ROOT/".references"/STEM
    after=[baseline.browser(r["width"],r["theme"]) for r in before["runs"]]
    def signature(run):
        return [(s["cycle"],s["operation"],s["query"],s["target"]) for s in run["steps"]]
    for a,b in zip(before["runs"],after,strict=True):
        assert a["browser"]==b["browser"] and signature(a)==signature(b)
        for run,source in [(a,old_index),(b,index)]:
            item,=run["resources"]
            assert (item["file"],item["decoded"])==(source["asset"]["name"],source["asset"]["bytes"])
    evidence=dict(build=build["commit"],baseline=before["build"],links=links,asset=index["asset"],previous_asset=old_index["asset"],
                  browser_script=digest(baseline.SCRIPT),before_ms=stats(before["runs"]),after_ms=stats(after),runs=after,
                  scope="同一机器本地按序检查，每个宽度独立浏览器会话。含自动操作，未限速。没有测线上延迟或实际内存释放时刻。")
    write(HERE/(STEM+".json"),evidence)
    library.WORK=baseline.WORK
    library.OUT=ROOT/"output/playwright"/STEM
    library.OUT.mkdir(parents=True,exist_ok=True)
    previous=read(library.SCRIPT.with_suffix(".json"))
    rerun=[library.browser(r["width"],r["theme"]) for r in previous["runs"]]
    for a,b in zip(previous["runs"],rerun,strict=True):
        for x,y in zip(a["runs"],b["runs"],strict=True):
            for k in ("query","target","title","marker","description","anchor"):
                assert x[k]==y[k]
    write(HERE/(STEM+"-library.json"),dict(build=build["commit"],script=digest(library.SCRIPT),runs=rerun))


if __name__=="__main__":
    assert __debug__
    main()
