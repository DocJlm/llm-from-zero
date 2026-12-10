"""Validate the revised article against the Lab91 locator, two Python runs and local site."""
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile
from part17_reader_zip import ROOT,HERE,digest,read,write

anchors=import_module("reading-position-render")
review=anchors.review
data=import_module("joint-evidence-data")
stem="joint-evidence"


def verify():
    files=[HERE/(stem+s+".json") for s in ("-test","-build","-data-3.12.4","-data-3.13.7","-index","")]
    tests,build,ref,other,index,browser=map(read,files)
    assert tests["commit"]==build["commit"]==browser["commit"]
    assert tests["exit"]==tests["fail"]==tests["skipped"]==build["exit"]==0 and tests["pass"]==618
    assert ref.pop("python")=="3.12.4" and other.pop("python")=="3.13.7" and ref==other
    tests91,locate,source=[HERE/(stem+s+".json") for s in ("-tests-lab91","-locate","-input")]
    meta=HERE/"part15-retrieval-bundle.json"
    package=read(meta)
    archive_file=ROOT/package["archive"]
    assert digest(archive_file)==package["sha256"]
    proof=read(locate)
    assert ref["document"]==proof["document"]==digest(data.DOC)
    assert ref["runner"]==proof["runner"]==digest(Path(data.__file__))
    assert ref["code"]==data.sha256(data.listing("python").encode()).hexdigest()
    assert len(ref["probes"])==11 and ref["output"]==data.listing("text").splitlines()
    assert read(source)=={k:ref[k] for k in ("question","records")}
    assert proof["input"]["sha256"]==digest(source)
    assert proof["direct_ids_match"] and proof["issued_packets"]==0 and proof["tokens"]==569
    assert len(proof["matches"])==3 and proof["wrong_row"]=="citation_rejected"
    for row in proof["matches"]:
        assert row["quote"]==ref["records"][row["evidence_id"]] and row["support_status"]=="not_reviewed"
        assert row["utf8_text_bytes"]==[0,len(row["quote"].encode())] and row["matches_found"]==1
    lab=read(tests91)
    assert lab["successful"] and lab["tests_run"]==7 and not lab["errors"] and not lab["failures"]
    evidence=[tests91,locate,source,meta,archive_file,data.DOC,Path(data.__file__)]
    with ZipFile(archive_file) as z:
        assert len(z.namelist())==len(package["members"])==1236
        for name,h in package["members"].items():
            assert data.sha256(z.read("application-retrieval/"+name)).hexdigest()==h
    for row in lab["files"]:
        assert row["sha256"]==digest(ROOT/row["path"])==package["members"][row["path"]]
        evidence.append(ROOT/row["path"])
    assert index["checker"]==digest(HERE/"split-ties-index.mjs")
    assert index["priorChecks"]==422 and len(index["hits"])==32
    assert all(0<h["rank"]<=16 for h in index["hits"])
    ids=["join-evidence","join-replay"]
    assert [h["id"].split("#")[-1] for h in index["hits"][-3:]]==ids+[ids[-1]]
    assert browser["driver"]==digest(HERE/(stem+".py")) and browser["script"]==digest(HERE/(stem+".js"))
    assert [(r["width"],r["theme"]) for r in browser["runs"]]==[(320,"dark"),(390,"light"),(1280,"light")]
    for r in browser["runs"]:
        assert not r["errors"] and r["output"]==ref["output"]
        assert r["download"]==digest(archive_file) and dict(r["cells"])==ref["records"]
        assert r["copyMatches"] and r["shots"] and [a.split("#")[-1] for a in r["linked"]]==ids
        for name,h in r["shots"].items():
            f=ROOT/"output/playwright"/stem/name
            assert digest(f)==h
            evidence.append(f)
        assert [l["size"] for l in r["layouts"]]==list(range(16,23))
        for l in r["layouts"]:
            assert l["doc"]==r["width"] and l["font"]==str(l["size"])+"px"
            assert len(l["boxes"])==3 and all(b["visible"]+b["offset"]>=b["total"]-1 for b in l["boxes"])
    old=read(HERE/"client-queue-render.json")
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
    for path in (archive_file,):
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
                     HERE/"client-queue-render.json",HERE/"math-lean-ssr-after.json",Path(ssr.__file__),
                     HERE/"math-lean-render.py",HERE/(stem+".js"),HERE/(stem+".py"),
                     HERE/"split-ties-index.mjs",HERE/"search-status-build.py"])
    return dict(commit=build["commit"],baseline=old["commit"],site=site,tests=tests["pass"],targets=targets,
                parts=index["parts"],queries=index["priorChecks"]+len(index["hits"]),output=ref["output"],
                math=old["math"],downloads=old["downloads"],
                evidence={f.relative_to(ROOT).as_posix():digest(f) for f in evidence},
                scope="第 1509 节本地普通构建。三种模拟视口、代码复制与下载。核三条教学记录与真实分词，未生成回答、检查真机、联网部署或重跑全站浏览器巡检。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["site"]["checks"],result["targets"],result["parts"],result["queries"])
