"""Check the built HTML, real search and downloads plus the 48 keyboard-selected records."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

anchors = import_module("reading-position-render")
review = anchors.review
exercise = import_module("kimi-sparse").exercise
stem = "topic-project"


def verify_browser(ui,replay):
    history = replay["history"]
    assert [(r["width"],r["theme"]) for r in ui["runs"]] == [(320,"dark"),(390,"light"),(1280,"light")]
    assert not ui["errors"]
    for run in ui["runs"]:
        assert run["download"] == {"bytes":replay["bytes"],"sha256":replay["archive_sha256"]}
        assert run["links"] == ["zh-cn/course/12-training-systems/training-precision",
                                "zh-cn/course/06-transformer/residual-normalization-ffn"]
        assert [s["size"] for s in run["measures"]]==[16,19,22]*3
        snaps=run["snapshots"]
        assert [s["step"] for s in snaps] == ([17,*range(1,49)] if run["width"]==390 else [17,1,48])
        for s in snaps:
            step = s["step"]
            row=history[step-1]
            best=max(history[:step],key=lambda r:r["valid_hits"])
            assert s["selectedBar"]==best["step"] and s["bars"]==step
            expected=[ "、".join(row["ids"]),f"{row['valid_hits']} / 3　{row['valid_loss']:.4f}",
                       f"第 {best['step']} 步",f"第 {step+1} 步 · "+"、".join(history[step]["ids"]) if step<48 else "48 步已走完"]
            assert s["rows"]==expected,(step,s["rows"],expected)


def main():
    build,tests,index,browser=[read(HERE/f"{stem}-{x}.json") for x in ("build","test","index","browser")]
    assert build["commit"]==tests["commit"]==browser["commit"] and build["exit"]==tests["exit"]==tests["fail"]==tests["skipped"]==0
    assert tests["pass"]>=618 and browser["script"]==digest(HERE/(stem+"-browser.js"))
    pack=read(HERE/"part04-project-replay.json")
    verify_browser(browser["result"],pack)
    site=review.verify_site(anchors.dist)
    math,search,archives=map(read,(review.MATH,review.SEARCH,review.ARCHIVE))
    targets=anchors.verify_index(search["asset"],math,search["asset"]["documents"])
    assert not targets["missing"] and not targets["multiple"]
    assert all(index["asset"][k]==v for k,v in site["search"].items())
    assert index["asset"]==search["asset"] and not archives["missing"]
    pkg,=[p for p in archives["files"] if p["path"].endswith("/neural-networks-v1.zip")]
    assert pkg["sha256"]==pack["archive_sha256"] and pkg["bytes"]==pack["bytes"]
    assert math["pages"]==512 and search["indexedArticles"]==505 and search["indexedNavigation"]==7
    assert index["priorChecks"]+len(index["hits"])==494 and all(r["rank"]==1 for r in index["hits"][-4:])
    inputs=[Path(__file__),HERE/(stem+"-browser.js"),HERE/"part04-project-replay.json",review.MATH,review.SEARCH,review.ARCHIVE,
            *(HERE/f"{stem}-{x}.json" for x in ("test","build","index","browser"))]
    result=dict(commit=build["commit"],site=site,tests=tests["pass"],targets=targets,queries=494,
                math={k:v for k,v in math.items() if k!="files"},archives=archives["archives"],linked_from=pkg["from_pages"],
                evidence={p.relative_to(ROOT).as_posix():digest(p) for p in inputs})
    write(HERE/(stem+"-render.json"),result)
    print(result["tests"],result["queries"],result["targets"]["documents"],result["math"],result["archives"])


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--browser":
        script=HERE/(stem+"-browser.js")
        build=read(HERE/(stem+"-build.json"))
        assert build["exit"]==0
        (ROOT/"tmp").mkdir(exist_ok=True)
        result=exercise(sys.argv[2],script)
        verify_browser(result,read(HERE/"part04-project-replay.json"))
        write(HERE/(stem+"-browser.json"),dict(commit=build["commit"],script=digest(script),result=result))
    else:
        main()
