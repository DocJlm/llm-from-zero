"""Verify the new reader exercise and compare the complete static site with its recorded baseline."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import ROOT,HERE,digest,read,write

anchors=import_module("reading-position-render")
review=anchors.review
data=import_module("save-race-data")
stem="save-race"


def verify():
    files=[HERE/(stem+s+".json") for s in ("-test","-build","-data","-index","")]
    tests,build,ref,index,browser=map(read,files)
    assert tests["commit"]==build["commit"]==browser["commit"]
    assert tests["exit"]==tests["fail"]==tests["skipped"]==build["exit"]==0 and tests["pass"]==618
    assert ref["runner"]==digest(Path(data.__file__)) and ref["document"]==digest(data.DOC)
    assert ref["bundle_manifest"]==digest(data.MANIFEST)
    package=read(data.MANIFEST)
    installed=ref["installed"]
    assert digest(ROOT/package["archive"])==installed["archive"]==package["sha256"]
    assert len(package["members"])==installed["members"]==943
    wheel=data.LAB/"results/release-build-v8"/data.WHEEL
    assert digest(wheel)==installed["wheel"]==package["members"]["dist/"+data.WHEEL]
    assert len(ref["script"])==2 and ref["script"][0]["code"]==data.sha256(data.reader_script().encode()).hexdigest()
    assert [r["stdout"][-1] for r in ref["script"]]==["2 先查原回执","2 补记修订号"]
    assert [s["case"] for s in ref["runs"]]==["repeat","reuse","distinct"]
    for s,expected in zip(ref["runs"],["committed","operation_conflict","revision_conflict"],strict=True):
        assert s["threads"]==2 and s["prior"]==[1,1]
        assert sorted(s["returned"])==sorted(["committed",expected])
        assert s["replay_after_reopen"] and s["locked_old_receipt_matches"]
        assert s["locked_new"]=="note_write_forbidden" and s["hidden_note"] is None
        assert s["hidden_query_replay_new"]==["source_forbidden"]*3
        assert s["after"]["current"]==s["restricted"]["current"]=="n1:r2"
        assert s["after"]["versions"]==s["restricted"]["versions"] and len(s["after"]["saves"])==2
        assert s["final"]["current"]=="n1:r3" and len(s["final"]["saves"])==3
    http=read(HERE/(stem+"-http.json"))
    assert http["installed"]==installed and http["runner"]==digest(HERE/(stem+"-http.py"))
    assert http["helper"]==ref["runner"] and len(http["cases"])==3
    for row,wire in zip(ref["runs"],http["cases"],strict=True):
        assert wire["case"]==row["case"] and wire["read_revisions"]==[1,1]
        assert sorted(row["returned"])==sorted(r["result"] for r in wire["responses"])
        assert all(v["status"]==(200 if v["result"]=="committed" else 409) for v in wire["responses"])
        assert wire["closed"] and wire["identical_receipt"] and wire["db"]["current"]=="n1:r2"
        assert len(wire["db"]["saves"])==2 and len(wire["db"]["versions"])==2
        assert wire["write_disabled"]==dict(lookup=200,replay=200,fresh=403)
        assert wire["scope_removed"]==dict(lookup=403,replay=403,fresh=403,source=403,note="redacted")
        assert wire["restarted"]==dict(old_token=401,new_token=200,attempts=1,unchanged_rows=True)
    assert index["checker"]==digest(HERE/"split-ties-index.mjs")
    assert index["priorChecks"]==422 and len(index["hits"])==24
    assert all(0<h["rank"]<=16 for h in index["hits"])
    ids=["two-editors","save-replay"]
    assert [h["id"].split("#")[-1] for h in index["hits"][-2:]]==ids
    assert browser["driver"]==digest(HERE/(stem+".py")) and browser["script"]==digest(HERE/(stem+".js"))
    assert [(r["width"],r["theme"]) for r in browser["runs"]]==[(320,"dark"),(360,"light"),(1280,"light")]
    past=HERE/(stem+"-before.json")
    before=read(past)
    assert before["commit"]=="b7097ceefdfe29bc351315ed121cf760a30afa72"
    evidence=[past,HERE/(stem+"-http.py"),HERE/(stem+"-http.json")]
    widths=[]
    for prev,r in zip(before["runs"],browser["runs"],strict=True):
        assert (prev["width"],prev["theme"],prev["browser"])==(r["width"],r["theme"],r["browser"])
        assert len(prev["layouts"])==len(r["layouts"])==7
        assert prev["download_sha256"]==r["download_sha256"]
        for name,h in prev["shots"].items():
            f=ROOT/"output/playwright"/stem/name
            assert digest(f)==h
            evidence.append(f)
        for earlier,later in zip(prev["layouts"],r["layouts"],strict=True):
            assert earlier["size"]==later["size"]
            x,y=earlier["boxes"][0],later["boxes"][0]
            assert x["visible"]==y["visible"]==y["total"] and y["offset"]==0
            if r["width"]<400:
                assert x["total"]>x["visible"]
            widths.append(dict(width=r["width"],font=later["size"],before=x["total"],after=y["total"],available=y["visible"]))
        assert not r["errors"] and r["download_sha256"]==installed["archive"]
        assert r["copyMatches"] and r["shots"] and [a.split("#")[-1] for a in r["linked"]]==ids
        assert r["cells"]==browser["runs"][0]["cells"] and len(r["cells"])==4
        for name,h in r["shots"].items():
            f=ROOT/"output/playwright"/stem/name
            assert digest(f)==h
            evidence.append(f)
        assert [l["size"] for l in r["layouts"]]==list(range(16,23))
        for l in r["layouts"]:
            assert l["doc"]==r["width"] and l["font"]==str(l["size"])+"px"
            assert all(b["visible"]+b["offset"]>=b["total"]-1 for b in l["boxes"])

    old=read(HERE/"integer-accumulator-render.json")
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
    assert next(r for r in archive["files"] if r["path"].endswith("/assistant-workbook.zip"))["sha256"]==installed["archive"]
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
                     data.DOC,data.MANIFEST,Path(data.__file__),wheel,ROOT/package["archive"],
                     HERE/"integer-accumulator-render.json",HERE/"math-lean-ssr-after.json",Path(ssr.__file__),
                     HERE/"math-lean-render.py",HERE/(stem+".js"),HERE/(stem+".py"),
                     HERE/"split-ties-index.mjs",HERE/"search-status-build.py"])
    return dict(commit=build["commit"],baseline=old["commit"],site=site,tests=tests["pass"],targets=targets,
                parts=index["parts"],queries=index["priorChecks"]+len(index["hits"]),
                math=old["math"],downloads=old["downloads"],table=widths,
                evidence={f.relative_to(ROOT).as_posix():digest(f) for f in evidence},
                scope="第 1514 节本地普通构建，三种模拟视口和下载。安装后分别检查业务方法与两个本地 HTTP 客户端。未测助手网页并发、设备或公网。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["site"]["checks"],result["targets"],result["parts"],result["queries"])
