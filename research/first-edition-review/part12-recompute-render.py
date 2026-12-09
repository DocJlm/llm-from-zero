"""Confirm the 1202/1206 production build, archived examples and rendered article path."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import ROOT, HERE, read, write, digest

anchors=import_module("reading-position-render")
review=anchors.review
measure=import_module("part12-recompute-data")
stem="part12-recompute"


def verify():
    files=[HERE/(stem+s+".json") for s in ("-test","-build","-data","-tensors","-index","")]
    tests,build,data,tensors,index,browser=map(read,files)
    assert tests["commit"]==build["commit"]==browser["commit"]
    assert tests["exit"]==tests["fail"]==tests["skipped"]==build["exit"]==0 and tests["pass"]==603
    assert data["runner"]==digest(Path(measure.__file__))
    assert data["documents"]=={f.name:digest(f) for f in (measure.A,measure.B,measure.TABLE)}
    assert tensors["runner"]==digest(HERE/(stem+"-tensors.py"))
    assert tensors["source"]==measure.BASE
    assert all(digest(ROOT/f)==h for f,h in tensors["files"].items())
    assert tensors["checks"]["gradients"]["elements"]==1936
    assert all(c["equal_bytes"] for c in tensors["checks"].values())
    assert index["checker"]==digest(HERE/"split-ties-index.mjs")
    assert index["priorChecks"]==422 and len(index["hits"])==9 and all(0<h["rank"]<=16 for h in index["hits"])
    assert browser["driver"]==digest(HERE/(stem+".py")) and browser["script"]==digest(HERE/(stem+".js"))
    assert [(r["width"],r["theme"]) for r in browser["runs"]]==[(320,"dark"),(360,"light"),(1280,"light")]
    for r in browser["runs"]:
        assert not r["errors"] and r["download_sha256"]==data["archive"] and len(r["shots"])==2
        assert all(digest(ROOT/"output/playwright"/stem/name)==sha for name,sha in r["shots"].items())
        assert [s["index"] for s in r["states"]]==[1,*range(11),1,1]
        for s in r["states"]:
            stage=data["stages"][s["index"]]
            a,b,total=[stage[k] for k in ("owned","packed","union")]
            assert s["bytes"]==[a,b,a+b-total,total] and s["doc"]==r["width"]
        assert {l["font"] for l in r["layouts"]}=={f"{i}px" for i in range(16,23)}
        assert all(l["open"] and not l["overflow"] and l["doc"]==r["width"] for l in r["layouts"])
        for i,path in enumerate(("ordinary","checkpoint")):
            row=data[path]
            assert [v[i] for v in r["nums"]]==[row[k] for k in ("block_overlap","other_overlap","only_packed","packed")]
    old=read(HERE/"part12-profiling-render.json")
    site=review.verify_site(anchors.dist)
    normal=site["checks"]
    assert all(normal[k]==old["site"]["checks"][k] for k in ("catalog","kinds","checked","page_count"))
    assert all(site[k]==old["site"][k] for k in ("sitemap_urls","extra_sitemap"))
    asset=read(review.SEARCH)["asset"]
    assert index["asset"]==asset and all(asset[k]==v for k,v in site["search"].items())
    math=read(review.MATH)
    assert old["math"]=={k:v for k,v in math.items() if k!="files"}
    targets=anchors.verify_index(asset,math,old["targets"]["documents"]+2)
    assert not targets["multiple"] and targets["routes"]==old["targets"]["routes"]
    archive=read(review.ARCHIVE)
    assert digest(review.ARCHIVE)==old["evidence"][review.ARCHIVE.name] and not archive["missing"]
    assert next(r for r in archive["files"] if r["path"].endswith("/training-systems.zip"))["sha256"]==data["archive"]
    checks=[*files,review.SEARCH,review.MATH,review.ARCHIVE,Path(anchors.__file__),Path(__file__)]
    return dict(commit=build["commit"],baseline=measure.BASE,site=site,tests=tests["pass"],targets=targets,
                parts=index["parts"],queries=index["priorChecks"]+len(index["hits"]),
                math=old["math"],downloads=old["downloads"],
                evidence={f.relative_to(ROOT).as_posix():digest(f) for f in checks},
                scope="普通构建。两节课堂的三个模拟视口、十一处观察、七档字号及实下载。未重做分包预演，未上线。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["site"]["checks"],result["targets"],result["math"],result["downloads"]["archives"])
