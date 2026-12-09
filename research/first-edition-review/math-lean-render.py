"""Verify first-load savings against SSR and client navigation on the same corpus."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import ROOT,HERE,digest,read,write

anchors=import_module("reading-position-render")
review=anchors.review
data=import_module("math-lean")
ssr=import_module("math-lean-ssr")
stem="math-lean"


def per_page(traces):
    counts={}
    assets=anchors.dist/"assets"
    for slug,(n,_) in traces.items():
        name="zh-cn_"+slug.replace("/","_")+".md."
        lean,=assets.glob(name+"*.lean.js")
        full=lean.with_name(lean.name.replace(".lean.js",".js"))
        assert full.read_bytes().count(b"katex-mathml")==n,(slug,n)
        remaining=lean.read_bytes().count(b"katex-mathml")
        assert remaining<=n
        if remaining:counts[slug]=remaining
    return counts


def measure(before,after):
    rows=[]
    for group in (before,after):
        assert group["script"]==digest(HERE/(stem+".js")) and group["driver"]==digest(HERE/(stem+".py"))
        assert [(r["width"],r["theme"]) for r in group["runs"]]==[(320,"dark"),(1280,"light")]
        assert group["modules"]["full"]["markers"]==20030
    for a,b in zip(before["runs"],after["runs"],strict=True):
        assert not a["errors"] and not b["errors"] and a["browser"]==b["browser"]
        assert a["keyboardIndex"]==b["keyboardIndex"]>=0
        assert len(a["checks"])==len(b["checks"])==6
        for x,y in zip(a["checks"],b["checks"],strict=True):
            assert {k:v for k,v in x.items() if k!="resources"}=={k:v for k,v in y.items() if k!="resources"}
            assert y["accessible"] and not y["overflow"] and not y["mismatches"] and y["original"]==y["count"]
            if y["first"]:
                old,=x["resources"]
                new,=y["resources"]
                assert new["file"].endswith(".lean.js") and old["file"].endswith(".lean.js")
                assert all(0<new[k]<old[k] for k in ("encoded","decoded"))
                rows.append(dict(width=b["width"],name=y["name"],before=old,after=new))
    assert len(rows)==6
    return rows


def verify_routes(revision):
    runner=import_module("math-lean-routes")
    routes=read(HERE/"math-lean-routes.json")
    assert routes["commit"]==revision and routes["driver"]==digest(Path(runner.__file__))
    assert routes["script"]==digest(runner.JS)
    rows=runner.plan()
    batches=[rows[i:i+24] for i in range(0,len(rows),24)]
    modes={False:{},True:{}}
    for j,(batch,entry) in enumerate(zip(batches,routes["groups"],strict=True)):
        assert entry["key"]["commit"]==revision and entry["key"]["driver"]==routes["driver"]
        assert (entry["width"],entry["theme"])==((1280,"light") if j%2 else (360,"dark"))
        runner.verify(batch,entry)
        for c in entry["checks"]:
            assert c["key"] not in modes[c["spa"]]
            modes[c["spa"]][c["key"]]=[c["count"],c["hash"]]
    assert modes[False]==modes[True] and len(modes[False])==428
    count=sum(n for n,h in modes[False].values())
    assert count==20030
    return dict(pages=len(modes[False]),passes=2,formulas_per_pass=count,groups=len(batches))


def verify():
    files=[HERE/(stem+s+".json") for s in ("-test","-build","-before","-after","-ssr-before","-ssr-after","-index")]
    tests,build,before,after,old_ssr,new_ssr,index=map(read,files)
    old=read(HERE/"field-evidence-render.json")
    assert tests["commit"]==build["commit"]==after["commit"]==new_ssr["commit"]
    assert old["commit"]==before["commit"]==old_ssr["commit"]
    assert tests["exit"]==tests["fail"]==tests["skipped"]==build["exit"]==0 and tests["pass"]==615
    assert old_ssr["checker"]==new_ssr["checker"]==digest(Path(ssr.__file__))
    assert old_ssr["source"]==old["evidence"][review.MATH.relative_to(ROOT).as_posix()]
    assert old_ssr["formulas"]==new_ssr["formulas"] and ssr.capture("after")==new_ssr
    disk=data.modules()
    # Only the top-five records are tuples in memory and arrays in the saved JSON.
    for group in disk.values():
        group["largest"]=[list(row) for row in group["largest"]]
    assert after["modules"]==disk
    assert before["modules"]["lean"]["count"]==after["modules"]["lean"]["count"]==513
    comparison=measure(before,after)
    routes=verify_routes(build["commit"])
    remaining=per_page(new_ssr["formulas"])
    assert not remaining and disk["lean"]["markers"]==disk["lean"]["over500k"]==0
    assert index["checker"]==digest(HERE/"split-ties-index.mjs")
    assert index["priorChecks"]==422 and len(index["hits"])==19
    assert all(0<h["rank"]<=16 for h in index["hits"])
    site=review.verify_site(anchors.dist)
    checks=site["checks"]
    assert all(checks[k]==old["site"]["checks"][k] for k in ("catalog","kinds","checked","page_count"))
    assert all(site[k]==old["site"][k] for k in ("sitemap_urls","extra_sitemap"))
    asset=read(review.SEARCH)["asset"]
    assert index["asset"]==asset and all(asset[k]==v for k,v in site["search"].items())
    math=read(review.MATH)
    assert old["math"]=={k:v for k,v in math.items() if k!="files"}
    targets=anchors.verify_index(asset,math,old["targets"]["documents"])
    assert not targets["multiple"] and targets["routes"]==old["targets"]["routes"]
    archive=read(review.ARCHIVE)
    assert digest(review.ARCHIVE)==old["evidence"][review.ARCHIVE.relative_to(ROOT).as_posix()] and not archive["missing"]
    assert checks["body_local_links"]==old["site"]["checks"]["body_local_links"]
    evidence=[*files,review.SEARCH,review.MATH,review.ARCHIVE,Path(anchors.__file__),Path(__file__),
              HERE/"math-lean-routes.json",HERE/"math-lean-routes.py",HERE/"math-lean-routes.js",
              ROOT/"docs/.vitepress/math-lean.mjs",ROOT/"tests/math-lean.test.mjs",ROOT/"docs/.vitepress/config.mjs",Path(data.__file__),
              Path(ssr.__file__),HERE/(stem+".js"),HERE/"split-ties-index.mjs",HERE/"search-status-build.py"]
    return dict(commit=build["commit"],baseline=old["commit"],site=site,tests=tests["pass"],targets=targets,
                parts=index["parts"],queries=index["priorChecks"]+len(index["hits"]),browser_routes=routes,
                math=old["math"],downloads=old["downloads"],remaining=remaining,comparison=comparison,
                evidence={f.relative_to(ROOT).as_posix():digest(f) for f in evidence},
                scope="逐页比对静态公式原文及完整导航脚本的标记数。新版含公式的目录页均核直接载入与程序触发站内链接后的公式 DOM。另在三个长文页面、两种模拟视口对照新旧版本和首次加载脚本。未测线上流量、时延、真机或公式语义。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["site"]["checks"],result["targets"],result["parts"],result["queries"],len(result["remaining"]))
