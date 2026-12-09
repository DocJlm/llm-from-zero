"""Reconcile search, timing, status and the final ordinary build for this batch."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
from part17_reader_zip import ROOT,HERE,digest,read,write

post=import_module("search-postings-render")
review=post.review


def verify():
    records={k:HERE/("search-status"+k+".json") for k in ("","-build","-test","-index","-timing")}
    ui,build,tests,index,timing=[read(p) for p in records.values()]
    assert build["commit"]==tests["commit"]==ui["commit"]==timing["commit"]
    assert build["exit"]==tests["exit"]==tests["skipped"]==tests["fail"]==0 and tests["pass"]==592
    asset=read(review.SEARCH)["asset"]
    assert asset==timing["asset"]==ui["asset"]==index["asset"]
    assert index["checker"]==digest(HERE/"search-status-index.mjs")
    assert index["queries"]==len(index["checks"]) and len(index["checks"])>=152
    assert timing["script"]==digest(HERE/"local-search-baseline-20261209.js")
    assert ui["script"]==digest(HERE/"search-status.js")
    for k in ("limited","failure"):
        run=ui[k]
        assert not run["errors"] and run["noResults"] and run["value"]=="70"
        for name,h in run["shots"].items():
            assert digest(ROOT/"output/playwright/search-status"/name)==h
    assert ui["limited"]["requests"]==1 and ui["failure"]["aborted"]==1
    assert ui["limited"]["rule"]==read(HERE/"search-postings-limited.json")["rule"]
    site=review.verify_site(review.deploy.NORMAL)
    assert all(asset[k]==v for k,v in site["search"].items())
    old=read(HERE/"search-postings-render.json")
    assert site["checks"]==old["site"]["checks"] and site["sitemap_urls"]==old["site"]["sitemap_urls"]
    math=read(review.MATH)
    assert {k:v for k,v in math.items() if k!="files"}==old["math"]
    targets=post.render.verify_index(asset,math)
    assert targets==old["index"] and not targets["multiple"]
    archive=read(review.ARCHIVE)
    assert archive==json.loads(subprocess.check_output(
        ["git","show",old["compared_to"]+":"+review.ARCHIVE.relative_to(ROOT).as_posix()],cwd=ROOT))
    return dict(commit=build["commit"],tests=tests["pass"],site=site,targets=targets,math=old["math"],downloads=old["downloads"],
                terms=index["terms"],queries=index["queries"],timing=post.times(timing),limited_ms=ui["limited"]["totalMs"],
                evidence={p.name:digest(p) for p in [*records.values(),review.SEARCH,review.MATH,review.ARCHIVE,Path(__file__)]},
                scope="仅本地普通构建。页面内容与链接为静态检查。时间样本、窄屏截图、限速和故障注入的范围详见各单项记录。")


if __name__=="__main__":
    assert __debug__
    report=verify()
    write(Path(__file__).with_suffix(".json"),report)
    print(report["terms"],report["queries"],report["timing"],report["limited_ms"])
