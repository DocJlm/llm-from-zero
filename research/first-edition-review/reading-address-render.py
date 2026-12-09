"""Join verified browser measurements with the current ordinary build, search, math and ZIP checks."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import ROOT,HERE,digest,read,write

base=import_module("reading-position-render")
address=import_module("reading-address")
review=base.review
stem="reading-address"


def verify():
    files=[HERE/(stem+"-"+s+".json") for s in ("test","build","before","after","reflow","index")]
    tests,build,before,after,reflow,index=map(read,files)
    old=read(HERE/"flow-tracking-render.json")
    files.append(HERE/(stem+"-late.json"))
    late=read(files[-1])
    assert late["commit"]==build["commit"] and late["pages"]==after["pages"]
    assert late["script"]==digest(HERE/(stem+"-late.js")) and not late["errors"] and late["requests"]
    initial,held,final=(late[s] for s in ("initial","held","final"))
    assert (initial["labs"],held["labs"],final["labs"])==(6,0,6)
    assert held["index"]!=initial["index"]==final["index"]
    assert held["ordinal"]==initial["ordinal"]==final["ordinal"]
    assert held["previousIndexText"]!=initial["excerpt"]==final["previousIndexText"]
    assert initial["excerpt"]==held["excerpt"]==final["excerpt"]
    assert all(abs(row["top"]-initial["top"])<=2 for row in (held,final))
    assert before["commit"]==old["commit"]
    assert tests["commit"]==build["commit"]==after["commit"]==reflow["commit"]
    assert tests["exit"]==build["exit"]==tests["fail"]==tests["skipped"]==0 and tests["pass"]==610
    assert before["script"]==after["script"]==digest(HERE/(stem+".js"))
    for phase,rows in [("before",before),("after",after)]:
        address.verify(rows,phase)
        assert not rows["errors"]
        for name,h in rows["screens"].items():
            assert digest(ROOT/"output/playwright"/stem/name)==h
    for slug,h in after["pages"].items():
        assert digest(base.dist/("zh-cn/"+slug+".html"))==h
    assert all(bool(c["links"])==(c["suffix"]=="") for c in before["cases"])
    assert before["legacy"]["at"]==1250 and 70<=before["anchor"]["top"]<=210
    assert reflow["script"]==digest(HERE/"reading-position.js")
    assert reflow["runner"]==digest(HERE/"reading-position.py")
    assert len(reflow["checks"])==15 and all(c["ok"] for c in reflow["checks"]) and not reflow["errors"]
    assert reflow["max_delta"]==max(c["delta"] for c in reflow["checks"])<=2
    for name,h in reflow["shots"].items():
        assert digest(ROOT/"output/playwright/reading-position"/name)==h
    site=review.verify_site(base.dist)
    assert all(site[k]==old["site"][k] for k in ("checks","sitemap_urls","extra_sitemap"))
    assert index["checker"]==digest(HERE/"split-ties-index.mjs")
    assert index["priorChecks"]==422 and len(index["hits"])==14 and all(0<h["rank"]<=16 for h in index["hits"])
    asset=read(review.SEARCH)["asset"]
    assert index["asset"]==asset and all(asset[k]==v for k,v in site["search"].items())
    math=read(review.MATH)
    assert old["math"]=={k:v for k,v in math.items() if k!="files"}
    targets=base.verify_index(asset,math,old["targets"]["documents"])
    assert targets==old["targets"]
    archive=read(review.ARCHIVE)
    assert digest(review.ARCHIVE)==old["evidence"][review.ARCHIVE.relative_to(ROOT).as_posix()] and not archive["missing"]
    checks=[*files,review.SEARCH,review.MATH,review.ARCHIVE,Path(base.__file__),Path(__file__),
            HERE/(stem+".py"),HERE/(stem+"-reflow.py"),HERE/(stem+"-late.py"),HERE/"flow-tracking-render.json"]
    return dict(commit=build["commit"],baseline=before["commit"],site=site,tests=tests["pass"],targets=targets,
                parts=index["parts"],queries=index["priorChecks"]+len(index["hits"]),
                math=old["math"],downloads=old["downloads"],
                listed={k:sum(bool(c["links"]) for c in v["cases"]) for k,v in [("before",before),("after",after)]},
                max_delta={k:max(c[k] for c in after["cases"]) for k in ("delta","reopened")},
                reflow_max_delta=reflow["max_delta"],evidence={f.relative_to(ROOT).as_posix():digest(f) for f in checks},
                scope="本地普通构建，五种页面、两种模拟视口的分享与直达链接，另复核原来的 15 组段落定位。未测真机、跨设备、公网或分包部署。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print({k:result[k] for k in ("listed","max_delta","reflow_max_delta","parts","queries")})
