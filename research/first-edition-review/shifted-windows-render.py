"""Validate the reader's window controls against document positions and the delivered ZIP."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

anchors=import_module("reading-position-render")
review=anchors.review
stem="shifted-windows"


def verify_controls(snapshot,stream,owners):
    w,look,keep,i=(snapshot[k] for k in ("width","look","keep","focus"))
    last=len(stream)-1
    end=last if keep else last//w*w
    def context(pos):
        return [j for j in range(pos+1) if owners[j]==owners[pos]]
    def kept_context(pos):
        start=pos//w*w
        return [j for j in context(pos) if j>=max(0,start-look)] if pos<end else []
    scored=[pos for pos in range(end) if owners[pos]==owners[pos+1]]
    short=sum(kept_context(pos)!=context(pos) for pos in scored)
    visible=kept_context(i)
    status=("尾块已丢弃" if i>=end else "跨文档，忽略" if i not in scored else f"计分，目标编号 {stream[i+1]}")
    assert snapshot["visible"]==visible and snapshot["target"]==i+1
    assert snapshot["values"]==[status,"、".join(map(str,visible)) or "无",f"{len(scored)} 个",f"{short} 个"]


def browser(cli):
    script=HERE/(stem+"-browser.js")
    (ROOT/"tmp").mkdir(exist_ok=True)
    ui=import_module("kimi-sparse").exercise(cli,script)
    pack=read(HERE/(stem+"-pack.json"))
    docs=pack["documents"]
    flat=[token for doc in docs for token in doc]
    owners=[i for i,doc in enumerate(docs) for _ in doc]
    assert not ui["errors"] and [r["viewport"] for r in ui["runs"]]==[320,390,1280]
    for r in ui["runs"]:
        assert r["download"]==dict(sha256=pack["archive_sha256"],bytes=pack["bytes"])
        assert list(map(int,r["stream"]))==flat,(r["viewport"],r["stream"],flat)
        settings=r["settings"]
        assert len({(s["width"],s["look"],s["keep"]) for s in settings})==len(settings)==(50 if r["viewport"]==390 else 8)
        if r["viewport"]==390:
            assert [v["focus"] for v in r["positions"]]==list(range(15))*4
        for s in settings+r["positions"]:
            verify_controls(s,flat,owners)
    write(HERE/(stem+"-browser.json"),dict(commit=read(HERE/(stem+"-build.json"))["commit"],script=digest(script),result=ui))
    print([len(r["settings"]) for r in ui["runs"]],sum(len(r["positions"]) for r in ui["runs"]))


def main():
    build,tests,index,ui,pack=[read(HERE/f"{stem}-{x}.json") for x in ("build","test","index","browser","pack")]
    assert tests["commit"]==build["commit"]==ui["commit"] and tests["pass"]>=618 and build["exit"]==tests["exit"]==tests["fail"]==tests["skipped"]==0
    assert ui["script"]==digest(HERE/(stem+"-browser.js"))
    site=review.verify_site(anchors.dist)
    math,search,archives=map(read,(review.MATH,review.SEARCH,review.ARCHIVE))
    targets=anchors.verify_index(search["asset"],math,search["asset"]["documents"])
    assert not targets["missing"] and not targets["multiple"] and not archives["missing"]
    assert index["asset"]==search["asset"] and all(index["asset"][k]==v for k,v in site["search"].items())
    pkg,=[p for p in archives["files"] if p["path"].endswith("/text-language.zip")]
    assert pkg["sha256"]==pack["archive_sha256"] and pkg["bytes"]==pack["bytes"]
    assert math["pages"]==512 and search["indexedArticles"]==505 and search["indexedNavigation"]==7
    assert index["priorChecks"]+len(index["hits"])==497 and all(h["rank"]==1 for h in index["hits"][-3:])
    paths=[Path(__file__),HERE/(stem+"-browser.js"),review.MATH,review.SEARCH,review.ARCHIVE,
           *(HERE/(stem+"-"+s+".json") for s in ("build","test","index","browser","pack"))]
    result=dict(commit=build["commit"],tests=tests["pass"],site=site,targets=targets,queries=497,
                math={k:v for k,v in math.items() if k!="files"},archives=archives["archives"],linked_from=pkg["from_pages"],
                evidence={p.relative_to(ROOT).as_posix():digest(p) for p in paths})
    write(HERE/(stem+"-render.json"),result)
    print(result["tests"],result["queries"],targets["documents"],result["math"],result["archives"])


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--browser":
        browser(sys.argv[2])
    else:
        main()
