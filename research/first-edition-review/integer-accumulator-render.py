"""Bind the fixed-point exercise to the frozen package, browser and production index."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import ROOT,HERE,digest,read,write

anchors=import_module("reading-position-render")
review=anchors.review
data=import_module("integer-accumulator-data")
stem="integer-accumulator"


def verify():
    files=[HERE/(stem+s+".json") for s in ("-test","-build","-data","-index","")]
    tests,build,ref,index,browser=map(read,files)
    assert tests["commit"]==build["commit"]==browser["commit"]
    assert tests["exit"]==tests["fail"]==tests["skipped"]==build["exit"]==0 and tests["pass"]==618
    assert ref["runner"]==digest(Path(data.__file__)) and ref["document"]==digest(data.DOC)
    assert ref["manifest"]==digest(data.MANIFEST) and ref["vue"]==digest(data.VUE)
    assert ref["model"]==digest(data.MODEL) and ref["members"]==38
    assert ref["adder"]==digest(Path(data.adder.__file__))
    assert data.bounds()==ref["bounds"] and data.reference()==ref["paths"]
    assert data.examples(ROOT/data.PACK["archive"])==ref["examples"]
    assert digest(ROOT/data.PACK["archive"])==ref["archive"]
    assert index["checker"]==digest(HERE/"split-ties-index.mjs")
    assert index["priorChecks"]==422 and len(index["hits"])==22
    assert all(0<h["rank"]<=16 for h in index["hits"])
    assert browser["driver"]==digest(HERE/(stem+".py")) and browser["script"]==digest(HERE/(stem+".js"))
    assert [(r["width"],r["theme"]) for r in browser["runs"]]==[(320,"dark"),(360,"light"),(1280,"light")]
    for r in browser["runs"]:
        assert not r["errors"] and r["download_sha256"]==ref["archive"] and len(r["shots"])==2
        assert all(digest(ROOT/"output/playwright"/stem/name)==h for name,h in r["shots"].items())
        anchors_seen=[link.split("#")[-1] for link in r["linked"]]
        assert anchors_seen==["partial-overflow","integer-bound","integer-replay"]
        assert [(h["id"].split("#")[-1],h["rank"]) for h in index["hits"][-3:]]==[(a,1) for a in anchors_seen]
        assert [s["i"] for s in r["states"]]==list(range(24))
        for s in r["states"]:
            row=ref["paths"][s["i"]]
            assert s["bits"]==row["bits"] and s["reverse"]==row["reverse"]
            assert s["selected"]==[k==row["k"] for k in range(3)]
            assert s["codes"]==list(data.PAIRS[row["k"]])
            for point,step in zip(s["rows"],row["steps"],strict=True):
                assert point["values"]==[step[k] for k in ("exact","wrap","clip")]
                assert point["outside"]==step["outside"]
        assert [l["size"] for l in r["layouts"]]==list(range(16,23))
        assert all(not l["overflow"] and l["doc"]==r["width"] and l["height"]>=44 for l in r["layouts"])
    old=read(HERE/"math-lean-render.json")
    site=review.verify_site(anchors.dist)
    checks=site["checks"]
    assert all(checks[k]==old["site"]["checks"][k] for k in ("catalog","kinds","checked","page_count"))
    assert all(site[k]==old["site"][k] for k in ("sitemap_urls","extra_sitemap"))
    asset=read(review.SEARCH)["asset"]
    assert index["asset"]==asset and all(asset[k]==v for k,v in site["search"].items())
    math=read(review.MATH)
    assert old["math"]=={k:v for k,v in math.items() if k!="files"}
    targets=anchors.verify_index(asset,math,old["targets"]["documents"]+3)
    assert not targets["multiple"] and targets["routes"]==old["targets"]["routes"]
    archive=read(review.ARCHIVE)
    assert digest(review.ARCHIVE)==old["evidence"][review.ARCHIVE.relative_to(ROOT).as_posix()] and not archive["missing"]
    assert next(r for r in archive["files"] if r["path"].endswith("/inference-experiments.zip"))["sha256"]==ref["archive"]
    ssr=import_module("math-lean-ssr")
    original=read(HERE/"math-lean-ssr-after.json")
    assert original["commit"]==old["commit"] and original["checker"]==digest(Path(ssr.__file__))
    for row in math["files"]:
        path=ssr.DIST/(row["slug"]+".html")
        body=path.read_bytes().split(b"<main",1)[1].split(b"</main>",1)[0]
        spans=list(ssr.scan(body))
        assert original["formulas"][row["slug"]]==[len(spans),ssr.sha256(b"\0".join(spans)).hexdigest()]
    assert not import_module("math-lean-render").per_page(original["formulas"])
    evidence=[*files,review.SEARCH,review.MATH,review.ARCHIVE,Path(anchors.__file__),Path(__file__),
              data.DOC,data.MODEL,data.VUE,data.MANIFEST,Path(data.__file__),Path(data.adder.__file__),
              HERE/"math-lean-ssr-after.json",Path(ssr.__file__),HERE/"math-lean-render.py",HERE/(stem+".js"),
              HERE/(stem+".py"),HERE/"split-ties-index.mjs",HERE/"search-status-build.py",ROOT/"tests/integer-accumulator.test.mjs"]
    return dict(commit=build["commit"],baseline=old["commit"],site=site,tests=tests["pass"],targets=targets,
                parts=index["parts"],queries=index["priorChecks"]+len(index["hits"]),
                math=old["math"],downloads=old["downloads"],
                states=sum(len(r["states"]) for r in browser["runs"]),
                evidence={f.relative_to(ROOT).as_posix():digest(f) for f in evidence},
                scope="第 1306 节本地普通构建。三种模拟视口、下载与复跑。未测真机、部署或公网，无新增推理。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["site"]["checks"],result["targets"],result["parts"],result["queries"])
