"""Bind both article checks to the Lab96 wheel, local site, SHA records and previous build."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
from part17_reader_zip import ROOT,HERE,digest,read,write

anchors=import_module("reading-position-render")
review=anchors.review
data=import_module("save-race-data")
stem="text-limits"
OUT=ROOT/"output/playwright"/stem


def at(revision,path):
    name=path.relative_to(ROOT).as_posix()
    return json.loads(subprocess.check_output(["git","show",revision+":"+name],cwd=ROOT))


def app_checks(evidence):
    old,app,dist,replay=[read(HERE/(stem+s+".json")) for s in ("-before","","-distribution","-replay")]
    assert [c["received"] for c in old["checks"]]==[160,80,1024,80,1000] and old["backend_title"]==160
    assert app["helper"]==old["runner"]
    for suffix,run in (("-before",old),("",app)):
        for ext,key in ((".py","runner"),(".cjs","driver")):
            impl=HERE/(stem+suffix+ext)
            assert run[key]==digest(impl)
            evidence.append(impl)
    for f,h in replay["sources"].items():
        assert digest(ROOT/f)==h
        evidence.append(ROOT/f)
    assert replay["installed"]==app["package"] and dist["passed"] and dist["real_models"]==0
    assert dist["copy"]["init_error"]=="package_integrity" and dist["isolated_new_venvs"]==2
    assert replay["edit"]["reopened"]==[[1,5,"存"],[2,160,"🙂"],[3,160,"é"]]
    assert [r["http"]["case"] for r in replay["runs"]]==["repeat","reuse","distinct"]
    for r in replay["runs"]:
        assert r["method"]["threads"]==2 and r["http"]["closed"] and r["method"]["replay_after_reopen"]
    assert [r["width"] for r in app["runs"]]==[320,390,1280]
    trials=0
    for r in app["runs"]:
        assert not r["errors"] and r["stored_exactly"] and len(r["posts"])==5
        assert all(v==r["width"] for s,v in r["layouts"])
        assert digest(OUT/r["shot"])==r["sha256"]
        evidence.append(OUT/r["shot"])
        for case,saved,n in zip(r["cases"],r["saved"],[160,1024,160,2000,2000,2000],strict=True):
            assert saved["extra_rejected"] and saved["points"]==case["max"]==n
            assert [c[0] for c in case["checks"]]==[10,n-1,n,n+1,n+1,n]
            assert all((c[0]>n)==c[2] for c in case["checks"])
            trials+=len(case["checks"])
    package=read(data.MANIFEST)
    prior=at("65dbd9291",data.MANIFEST)
    assert package["members"].keys()==prior["members"].keys() and len(package["members"])==943
    changed=[n for n,h in package["members"].items() if prior["members"][n]!=h]
    assert len(changed)==3 and "START.txt" in changed
    assert package["sha256"]==digest(ROOT/package["archive"])==replay["archive"]
    assert app["package"]["wheel"]==package["members"]["dist/"+data.WHEEL]==dist["wheel_sha256"]
    for meta in (app["package"],old["package"]):
        ring=data.LAB/"results"/("release-build-"+meta["release"])
        assert meta["manifest"]==digest(ring/"package-manifest.json")
        assert meta["wheel"]==digest(ring/data.WHEEL)
        evidence.extend([ring/"package-manifest.json",ring/data.WHEEL])
    for name in changed:
        if name=="START.txt": continue
        f=data.LAB/"results/release-build-v9"/Path(name).name
        assert name.startswith("dist/") and digest(f)==package["members"][name]
        evidence.append(f)
    evidence.extend([ROOT/package["archive"],data.LAB/"ui/src/StudyAssistant.vue",data.LAB/"ui/src/style.css"])
    return dict(fields=6,trials=trials,archive=replay["archive"],wheel=app["package"]["wheel"],changed=changed)


def compare(browser,evidence):
    before=at("9b9167852",HERE/"text-limits-pages.json")
    assert before["commit"].startswith("3c16a0870")
    assert browser["driver"]==digest(HERE/(stem+"-pages.py"))
    assert browser["script"]==digest(HERE/(stem+"-pages.js"))
    replay=read(HERE/"text-limits-replay.json")
    table=[]
    for b,r,width in zip(before["runs"],browser["runs"],[320,390,1280],strict=True):
        assert b["width"]==r["width"]==width and b["theme"]==r["theme"]
        assert r["listings"] and not r["errors"] and r["download_sha256"]==replay["archive"]
        assert [a.split("#")[-1] for a in r["linked"]]==["title-budget","utf16-units"]
        assert b["linked"]==r["linked"]
        for row,old,nums in zip(r["cells"],b["cells"],replay["lengths"],strict=True):
            assert [row[0],*row[1].split("、")]==old and list(map(int,old[1:]))==nums
        for run in [b,r]:
            for name,h in run["shots"].items():
                assert digest(OUT/name)==h
                evidence.append(OUT/name)
        for current,old,size in zip(r["layouts"],b["layouts"],list(range(16,23))*2,strict=True):
            assert current["size"]==old["size"]==size and current["font"]==str(size)+"px"
            assert current["doc"]==width and current["anchor"]==old["anchor"]
            assert all(m["visible"]+m["offset"]>=m["total"]-1 for m in current["boxes"])
            if current["anchor"]=="utf16-units":
                box=current["boxes"][1]
                assert box["total"]==box["visible"]
                table.append(dict(width=width,font=size,before=old["boxes"][1]["total"],
                                  after=box["total"],available=box["visible"]))
    assert len(table)==21 and all(t["before"]==401 for t in table if t["width"]<400)
    return table


def verify():
    files=[HERE/(stem+s+".json") for s in ("-test","-build","-index","-pages","-before","","-distribution","-replay")]
    tests,build,index,browser=map(read,files[:4])
    assert tests["commit"]==build["commit"]==browser["commit"]
    assert tests["exit"]==tests["fail"]==tests["skipped"]==build["exit"]==0 and tests["pass"]==618
    assert index["checker"]==digest(HERE/"split-ties-index.mjs")
    assert index["priorChecks"]==422 and len(index["hits"])==26
    assert all(0<h["rank"]<=16 for h in index["hits"])
    assert [(h["id"].split("#")[-1],h["rank"]) for h in index["hits"][-2:]]==[("utf16-units",1),("title-budget",1)]
    evidence=[]
    app=app_checks(evidence)
    table=compare(browser,evidence)
    old=read(HERE/"save-race-render.json")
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
    ref=at("65dbd9291",review.ARCHIVE)
    entry,=[r for r in ref["files"] if r["path"].endswith("/assistant-workbook.zip")]
    entry.update(sha256=app["archive"],bytes=read(data.MANIFEST)["bytes"])
    assert ref==archive and old["downloads"]=={k:v for k,v in ref.items() if k!="files"}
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
                     HERE/"save-race-render.json",HERE/"math-lean-ssr-after.json",Path(ssr.__file__),
                     HERE/"math-lean-render.py",HERE/(stem+"-pages.js"),HERE/(stem+"-pages.py"),
                     HERE/"split-ties-index.mjs",HERE/"search-status-build.py"])
    return dict(commit=build["commit"],baseline=old["commit"],site=site,tests=tests["pass"],targets=targets,
                parts=index["parts"],queries=index["priorChecks"]+len(index["hits"]),app=app,table=table,
                math=old["math"],downloads=old["downloads"],
                evidence={f.relative_to(ROOT).as_posix():digest(f) for f in evidence},
                scope="本地普通构建，501 和 1514 两节在三种模拟视口核互链、代码和下载。静态公式与旧基线逐页核对。未重新跑全站浏览器巡检、真机或公网。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["site"]["checks"],result["targets"],result["parts"],result["queries"])
