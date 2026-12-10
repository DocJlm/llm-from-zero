"""Validate the revised article against the recorded CPU trace, two Python runs and local site."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import ROOT,HERE,digest,read,write

anchors=import_module("reading-position-render")
review=anchors.review
data=import_module("client-queue-data")
stem="client-queue"


def verify():
    files=[HERE/(stem+s+".json") for s in ("-test","-build","-data-3.12.4","-data-3.13.7","-index","")]
    tests,build,ref,other,index,browser=map(read,files)
    assert tests["commit"]==build["commit"]==browser["commit"]
    assert tests["exit"]==tests["fail"]==tests["skipped"]==build["exit"]==0 and tests["pass"]==618
    assert ref.pop("python")=="3.12.4" and other.pop("python")=="3.13.7" and ref==other
    evidence=[ROOT/name for name in ref["inputs"]]
    for name,h in ref["inputs"].items():
        assert digest(ROOT/name)==h
    assert ref["listing"]==data.sha256(data.listing("python").encode()).hexdigest()
    assert [r["waiting"]["peak"] for r in ref["rounds"]]==[5,4,4,5]
    assert [r["subprocess_calls"]["peak"] for r in ref["rounds"]]==[1,2,2,1]
    assert sum(len(r["records"]) for r in ref["rounds"])==24
    assert index["checker"]==digest(HERE/"split-ties-index.mjs")
    assert index["priorChecks"]==422 and len(index["hits"])==29
    assert all(0<h["rank"]<=16 for h in index["hits"])
    ids=["queue-area","queue-replay"]
    assert [h["id"].split("#")[-1] for h in index["hits"][-3:]]==ids+[ids[-1]]
    assert browser["driver"]==digest(HERE/(stem+".py")) and browser["script"]==digest(HERE/(stem+".js"))
    assert [(r["width"],r["theme"]) for r in browser["runs"]]==[(320,"dark"),(390,"light"),(1280,"light")]
    for r in browser["runs"]:
        assert not r["errors"] and r["output"]==ref["output"]
        assert r["downloads"]=={a.name:digest(a) for a in (data.EXP,data.CPU)}
        assert r["copyMatches"] and r["shots"] and [a.split("#")[-1] for a in r["linked"]]==ids
        for name,h in r["shots"].items():
            f=ROOT/"output/playwright"/stem/name
            assert digest(f)==h
            evidence.append(f)
        assert [l["size"] for l in r["layouts"]]==list(range(16,23))
        for l in r["layouts"]:
            assert l["doc"]==r["width"] and l["font"]==str(l["size"])+"px"
            assert len(l["boxes"])==2 and all(b["visible"]+b["offset"]>=b["total"]-1 for b in l["boxes"])
    old=read(HERE/"text-limits-render.json")
    site=review.verify_site(anchors.dist)
    checks=site["checks"]
    assert all(checks[k]==old["site"]["checks"][k] for k in ("catalog","kinds","checked","page_count"))
    assert all(site[k]==old["site"][k] for k in ("sitemap_urls","extra_sitemap"))
    asset=read(review.SEARCH)["asset"]
    assert index["asset"]==asset and all(asset[k]==v for k,v in site["search"].items())
    math=read(review.MATH)
    assert old["math"]=={k:v for k,v in math.items() if k!="files"}
    targets=anchors.verify_index(asset,math,old["targets"]["documents"]+2)
    assert not targets["multiple"] and targets["routes"]==old["targets"]["routes"]
    archive=read(review.ARCHIVE)
    assert digest(review.ARCHIVE)==old["evidence"][review.ARCHIVE.relative_to(ROOT).as_posix()] and not archive["missing"]
    for path in (data.EXP,data.CPU):
        assert next(r for r in archive["files"] if r["path"].endswith("/"+path.name))["sha256"]==digest(path)
    ssr=import_module("math-lean-ssr")
    original=read(HERE/"math-lean-ssr-after.json")
    assert original["checker"]==digest(Path(ssr.__file__))
    for row in math["files"]:
        path=ssr.DIST/(row["slug"]+".html")
        body=path.read_bytes().split(b"<main",1)[1].split(b"</main>",1)[0]
        spans=list(ssr.scan(body))
        assert original["formulas"][row["slug"]]==[len(spans),ssr.sha256(b"\0".join(spans)).hexdigest()]
    assert not import_module("math-lean-render").per_page(original["formulas"])
    evidence.extend([*files,review.SEARCH,review.MATH,review.ARCHIVE,Path(anchors.__file__),Path(__file__),
                     HERE/"text-limits-render.json",HERE/"math-lean-ssr-after.json",Path(ssr.__file__),
                     HERE/"math-lean-render.py",HERE/(stem+".js"),HERE/(stem+".py"),
                     HERE/"split-ties-index.mjs",HERE/"search-status-build.py"])
    return dict(commit=build["commit"],baseline=old["commit"],site=site,tests=tests["pass"],targets=targets,
                parts=index["parts"],queries=index["priorChecks"]+len(index["hits"]),output=ref["output"],
                math=old["math"],downloads=old["downloads"],
                evidence={f.relative_to(ROOT).as_posix():digest(f) for f in evidence},
                scope="第 1311 节本地普通构建。三种模拟视口、代码复制与下载。仅复算旧记录，未接入模型、检查真机、联网部署或重跑全站浏览器巡检。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["site"]["checks"],result["targets"],result["parts"],result["queries"])
