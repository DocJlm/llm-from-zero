"""Reconcile the six-lab download, numerical examples and local production routes."""
from importlib import import_module
from pathlib import Path
import json
import re
from part17_reader_zip import ROOT,HERE,digest,read,write

prod=import_module("production-links-20261209")
INDEX=ROOT/"research/proof-pages-v1/production-search.json"
MATH=ROOT/"research/proof-pages-v1/production-math.json"
ZIP=ROOT/"research/reader-archive-audit-v1/production-downloads.json"


def main():
    def data(key):
        return read(HERE/("math-reader-"+key+".json"))
    build,tests,panels,browser,bundle,listing=map(data,("build","test","panels","reader","bundle","listings"))
    assert build["commit"]==tests["commit"]==panels["commit"]==browser["build"]
    assert build["exit"]==tests["exit"]==tests["fail"]==tests["skipped"]==0
    assert tests["pass"]==564 and bundle["tests"]==108
    links=prod.check()
    links["build"]=build["commit"]
    assert links["catalog"]==panels["catalog_sha256"]
    assert links["page_count"]==panels["pages"]==509 and panels["panels"]==502
    assert not any(links[k] for k in ("sources_empty","mismatches","unresolved_body_targets"))
    assert links["checked"]["source_entries"]==panels["panel_entries"]
    assert listing["current"]["sha256"]==digest(ROOT/listing["source"])
    assert all(x["outcome"]["error"]=="ValueError" for x in listing["current"]["bad"])
    for run in browser["runs"]:
        assert not run["errors"] and run["zip_sha256"]==bundle["sha256"]
        for f,sha in run["shots"].items():
            assert digest(ROOT/"output/playwright/math-reader"/f)==sha
    math=read(MATH)
    search=read(INDEX)
    assert search["indexedNavigation"]==7 and search["indexedArticles"]==502 and not search["missing"]
    assert math["pages"]==509
    downloads=read(ZIP)
    assert downloads["archives"]==148 and not downloads["missing"]
    archive,=[v for v in downloads["files"] if v["path"]=="labs/math-ml/math-ml-v1.zip"]
    assert archive["sha256"]==bundle["sha256"] and len(archive["from_pages"])==10
    expected=[x for x in read(prod.CATALOG) if x["kind"]=="course" and x["order"] in [302,303,306,309,311,312,313,314]]
    assert len(expected)==8
    assert set(archive["from_pages"])=={"zh-cn/"+p["slug"]+".html" for p in expected}|{"zh-cn/labs/index.html","zh-cn/labs/document-splits.html"}
    counts={}
    alt=0
    for row in bundle["cases"]:
        actual=sum(x["correct"] for x in row["checks"])
        assert actual==row["correct"]
        key=f'{len(row["shared"])}:{actual}'
        counts[key]=counts.get(key,0)+1
        ones=sum(p[0] in "BC" for p in row["train"])
        alt+=int(all(x["lookup"] or x["truth"]==int(ones>=2) for x in row["checks"]))
    assert counts=={"0:0":2,"0:2":4,"2:2":40,"2:4":8,"4:4":16} and alt==24
    return dict(links=links,search=search,math={k:v for k,v in math.items() if k!="files"},
                downloads={k:v for k,v in downloads.items() if k!="files"},archive=archive,
                joint_counts=counts,perfect_if_tie_one=alt,
                measurements={f.name:digest(f) for f in [MATH,INDEX,ZIP,Path(__file__)]})


if __name__=="__main__":
    assert __debug__
    report=main()
    write(Path(__file__).with_suffix(".json"),report)
    print(report["links"]["checked"],report["math"],report["downloads"])
