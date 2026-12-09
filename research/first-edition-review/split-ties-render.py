"""Check the new Lab10 build against the prior catalog and verified ZIP list."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
from part17_reader_zip import ROOT,HERE,read,write,digest

anchors = import_module("reading-position-render")
review = anchors.review
previous = "dcab3eed14014d0bc71f00e8f2cd4aaa15d8b2e2"


def verify():
    files = [HERE/("split-ties"+s+".json") for s in ("-test","-build","-index","-reference","")]
    tests, build, index, reference, browser = map(read,files)
    assert tests["commit"] == build["commit"] == browser["commit"]
    assert tests["exit"] == tests["fail"] == tests["skipped"] == build["exit"] == 0
    assert tests["pass"] == 600
    assert reference["runner"] == digest(HERE/"split-ties-reference.py")
    assert reference["doc_sha256"] == digest(ROOT/"docs/zh-cn/labs/document-splits.md")
    assert index["checker"] == digest(HERE/"split-ties-index.mjs")
    assert index["priorChecks"] == 422 and len(index["hits"]) == 3
    assert all(0 < h["rank"] <= 16 for h in index["hits"])
    assert browser["script"] == digest(HERE/"split-ties.js") and browser["runner"] == digest(HERE/"split-ties.py")
    assert [(r["width"],r["theme"]) for r in browser["runs"]] == [(320,"dark"),(360,"light"),(1280,"light")]
    for run in browser["runs"]:
        assert set(run["seen"]) == set(range(1,141)) and not run["errors"]
        assert run["zip_sha256"] == reference["zip_sha256"] and len(run["shots"]) == 2
        for name,sha in run["shots"].items():
            assert digest(ROOT/"output/playwright/split-ties"/name) == sha
    old = read(HERE/"search-parts-render.json")
    site = review.verify_site(anchors.dist)
    normal = site["checks"]
    assert all(normal[k] == old["site"]["checks"][k] for k in ("catalog","kinds","checked","page_count"))
    assert all(site[k] == old["site"][k] for k in ("sitemap_urls","extra_sitemap"))
    asset = read(review.SEARCH)["asset"]
    assert index["asset"] == asset and all(asset[k] == v for k,v in site["search"].items())
    math = read(review.MATH)
    assert math["formulas"] == old["math"]["formulas"]+1
    assert math["display_formulas"] == old["math"]["display_formulas"]
    targets = anchors.verify_index(asset, math, old["targets"]["documents"]+1)
    assert not targets["multiple"] and targets["routes"] == old["targets"]["routes"]
    archive = read(review.ARCHIVE)
    baseline = json.loads(subprocess.check_output(
        ["git","show",previous+":"+review.ARCHIVE.relative_to(ROOT).as_posix()],cwd=ROOT))
    assert archive == baseline and not archive["missing"]
    checks = [*files,review.SEARCH,review.MATH,review.ARCHIVE,Path(anchors.__file__),Path(__file__)]
    return dict(commit=build["commit"],baseline=previous,site=site,tests=tests["pass"],targets=targets,
                parts=index["parts"],queries=index["priorChecks"]+len(index["hits"]),
                math={k:v for k,v in math.items() if k!="files"},
                downloads={k:v for k,v in archive.items() if k!="files"},
                evidence={f.name:digest(f) for f in checks},
                scope="普通构建的页面、公式标记、检索目标和 ZIP 静态复核。浏览器仅覆盖指定实验及三个模拟视口。前次分包预演早于本次修改。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["site"]["checks"]["body_local_links"],result["targets"],result["math"],result["downloads"]["archives"])
