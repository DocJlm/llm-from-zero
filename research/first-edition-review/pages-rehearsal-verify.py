"""Compare the two finished builds and the baseline without relying solely on package counts."""
from collections import Counter
import importlib
import json
import subprocess
from pathlib import Path
import sys
from xml.etree import ElementTree

from part17_reader_zip import ROOT,HERE,read,write,digest

prod=importlib.import_module("production-links-20261209")
deploy=importlib.import_module("pages-rehearsal")
ARCHIVE=ROOT/"research/reader-archive-audit-v1/production-downloads.json"
MATH=ROOT/"research/proof-pages-v1/production-math.json"
SEARCH=ROOT/"research/proof-pages-v1/production-search.json"


def sections(index):
    # VitePress assigns numeric IDs in build order. Compare the actual anchor multiset.
    command="""import {pathToFileURL} from 'node:url'
    const data = JSON.parse((await import(pathToFileURL(process.argv[1]))).default)
    const ids = Object.values(data.documentIds)
    if (ids.length !== data.documentCount) throw Error("document count mismatch")
    process.stdout.write(JSON.stringify(ids.sort()))"""
    ids=json.loads(subprocess.check_output(["node","--input-type=module","-e",command,str(index)]))
    assert {deploy.BASE.rstrip("/")+p["link"] for p in read(prod.CATALOG)} <= {i.split("#")[0] for i in ids}
    return ids


def verify_site(dist):
    prod.DIST=dist
    checks=prod.check()
    checks.pop("build")
    assert not any(checks[k] for k in ("mismatches","sources_empty","unresolved_body_targets"))
    catalog = read(prod.CATALOG)
    kinds = Counter(row["kind"] for row in catalog)
    assert checks["page_count"] == len(catalog) and checks["kinds"] == kinds
    page_text=(dist/"zh-cn/course/02-computer-python/command-line-and-config.html").read_text("utf8")
    assert "show_args.py" in page_text and "sys.argv" in page_text
    search=read(SEARCH)
    assert search["indexedArticles"] == len(catalog) - kinds["navigation"]
    assert search["indexedNavigation"] == kinds["navigation"] and not search["missing"]
    idx,=(dist/"assets/chunks").glob("*localSearchIndexroot*.js")
    # Check the site's auxiliary routes as well as the titles in the book catalog.
    ns="{http://www.sitemaps.org/schemas/sitemap/0.9}"
    locs=[el.text for el in ElementTree.parse(dist/"sitemap.xml").findall(".//"+ns+"loc")]
    assert len(set(locs))==len(locs) and all(s.startswith(deploy.HOST+deploy.BASE) for s in locs)
    expected={deploy.HOST+deploy.BASE+row["link"].lstrip("/") for row in read(prod.CATALOG)}
    assert expected<=set(locs),list(expected-set(locs))[:3]
    return dict(checks=checks,sitemap_urls=len(locs),extra_sitemap=sorted(set(locs)-expected),
                search=dict(name=idx.name,bytes=idx.stat().st_size,sha256=digest(idx)))


def main(folder):
    data=read(HERE/"pages-rehearsal.json")
    previous=read(HERE/"math-reader-review.json")
    final=read(HERE/"math-reader-final-build.json")
    tests=read(HERE/"pages-rehearsal-v2-test.json")
    staged=read(HERE/"pages-rehearsal-v2-build.json")
    panels=read(HERE/"math-reader-final-panels.json")
    routes=read(HERE/"pages-rehearsal-routes.json")
    assert final["commit"]==staged["commit"]==tests["commit"]==routes["commit"]==panels["commit"]
    assert tests["exit"]==staged["exit"]==final["exit"]==tests["skipped"]==tests["fail"]==0
    assert tests["pass"]==569
    assert panels["panels"]==502 and panels["sources"]==panels["panel_entries"]==2008
    ordinary=verify_site(deploy.NORMAL)
    release=verify_site(folder/"pages")
    assert ordinary["checks"]==release["checks"] and ordinary["sitemap_urls"]==release["sitemap_urls"]
    assert digest(folder/"manifest.json")==data["site_manifest_sha256"] and data["stage_start"]==staged["commit"]
    assert digest(ARCHIVE)==previous["measurements"]["production-downloads.json"]
    math=read(MATH)
    assert math["pages"]==509 and math["formulas"]==20007 and math["display_formulas"]==4166
    assert ordinary["search"]["sha256"]==read(SEARCH)["asset"]["sha256"]
    documents=sections(deploy.NORMAL/"assets/chunks"/ordinary["search"]["name"])
    assert documents==sections(folder/"pages/assets/chunks"/release["search"]["name"])
    queries=read(HERE/"pages-rehearsal-search.json")
    assert queries["commit"]==final["commit"] and len(queries["runs"])==3
    for run in queries["runs"]:
        assert len(run["hits"])==2 and not run["errors"]
        assert all(r["href"] in documents for r in run["hits"])
    packages=read(ARCHIVE)["files"]
    assert len(packages)==data["checked_zip_targets"]
    for package in packages:
        assert digest(deploy.NORMAL/package["path"])==package["sha256"],package["path"]
    normal=read(HERE/"math-reader-final.json")
    pages=read(HERE/"math-reader-pages.json")
    for run,stage_run in zip(normal["runs"],pages["runs"],strict=True):
        assert run["shots"]==stage_run["shots"] and run["seen"]==stage_run["seen"]
        for name,value in run["shots"].items():
            for suffix in ("pages","final"):
                assert digest(ROOT/f"output/playwright/math-reader-{suffix}"/name)==value
    assert normal["checks"]==pages["checks"]
    assert len(routes["runs"])==3 and all(r["verified"]==70 for r in routes["runs"])
    return dict(commit=final["commit"],default=ordinary,staged=release,
                matching_search_sections=len(documents),default_zip_hashes=len(packages),
                math={k:v for k,v in math.items() if k!="files"},
                lowest_text_contrast=[min(e["contrast"] for e in t["palette"]) for t in normal["checks"]],
                evidence={p.name:digest(p) for p in (MATH,SEARCH,ARCHIVE,Path(__file__))},
                scope="复跑成品网页的链接和公式检查。旧版下载记录用于比较相同 ZIP 的哈希，未据此推断外网下载。浏览器测试范围见单独记录。")


if __name__=="__main__":
    assert __debug__
    result=main(Path(sys.argv[1]).resolve(strict=True))
    write(Path(__file__).with_suffix(".json"),result)
    print(result["default"]["checks"]["checked"],result["default"]["sitemap_urls"],result["lowest_text_contrast"])
