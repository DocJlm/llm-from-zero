"""Verify the ordinary production site, its new equations and its three reader exercises."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

STEM = "deeper-math"
anchors = import_module("reading-position-render")
review = anchors.review


def check(cli):
    build, tests, index = [read(HERE/(STEM+s+".json")) for s in ("-build","-test","-index")]
    assert build["commit"] == tests["commit"] and build["exit"] == tests["exit"] == 0
    assert tests["pass"] == 618 and tests["fail"] == tests["skipped"] == 0
    old = read(HERE/"reader-inputs-render.json")
    expected = ["one-projection","predict-next-card","six-times-em","six-times-em"]
    hits = index["hits"][-4:]
    assert all(h["id"].endswith("#"+a) and 1<=h["rank"]<=16 for h,a in zip(hits,expected,strict=True))
    queries = index["priorChecks"]+len(index["hits"])
    assert queries == old["queries"]+4 and index["checker"] == digest(HERE/"split-ties-index.mjs")
    site = review.verify_site(anchors.dist)
    assert site["checks"]["checked"]["source_entries"] == old["site"]["checks"]["checked"]["source_entries"]+6
    assert index["asset"] == read(review.SEARCH)["asset"]
    assert all(index["asset"][k]==v for k,v in site["search"].items())

    def baseline(path):
        # The earlier build was recorded before the acceptance files were committed.
        name=path.relative_to(ROOT).as_posix()
        raw=subprocess.check_output(["git","show","0dc6c87c3:"+name],cwd=ROOT)
        assert sha256(raw).hexdigest()==old["evidence"][name]
        return json.loads(raw)

    math=read(review.MATH)
    prev={r["slug"]:r for r in baseline(review.MATH)["files"]}
    assert set(prev)=={r["slug"] for r in math["files"]}
    delta={r["slug"]:r["formulas"]-prev[r["slug"]]["formulas"] for r in math["files"]
           if r["formulas"]!=prev[r["slug"]]["formulas"]}
    assert sorted(v.rsplit("/",1)[-1] for v in delta)==["dot-products-linear-maps",
           "random-variables-and-distributions","regularization-and-early-stopping"] and min(delta.values())>0
    targets=anchors.verify_index(index["asset"],math,old["targets"]["documents"]+3)
    assert not targets["missing"] and not targets["multiple"]
    pack=read(HERE/"deeper-math-pack.json")
    downloads=read(review.ARCHIVE)
    added="labs/math-deeper/math-deeper-v1.zip"
    original=baseline(review.ARCHIVE)
    assert [r for r in downloads["files"] if r["path"]!=added]==original["files"]
    [new]=[r for r in downloads["files"] if r["path"]==added]
    assert new["sha256"]==pack["sha256"]==digest(ROOT/pack["file"])
    assert len(new["from_pages"])==4 and new["bytes"]==pack["bytes"]
    ui=import_module("kimi-sparse").exercise(cli,HERE/(STEM+".js"))
    assert not ui["errors"] and [r["width"] for r in ui["runs"]]==[320,390,1280]
    for row in ui["runs"]:
        assert row["sections"][-1]["download"]=={"bytes":pack["bytes"],"sha256":pack["sha256"]}
    files=[HERE/(STEM+s) for s in (".js","-pack.json","-pack.py","-build.json","-test.json","-index.json")]
    files.extend([Path(__file__),HERE/"kimi-sparse.py",HERE/"split-ties-index.mjs",review.SEARCH,
                  review.MATH,review.ARCHIVE,review.prod.CATALOG,ROOT/pack["file"]])
    return dict(commit=build["commit"],baseline=old["commit"],tests=tests["pass"],queries=queries,hits=hits,
                parts=index["parts"],targets=targets,site=site,math={k:v for k,v in math.items() if k!="files"},
                additional_formulas=delta,downloads=downloads["archives"],new_links=new["from_pages"],browser=ui,
                evidence={p.relative_to(ROOT).as_posix():digest(p) for p in files})


if __name__=="__main__":
    assert __debug__
    result=check(sys.argv[1])
    write(HERE/(STEM+"-render.json"),result)
    print(result["queries"],result["additional_formulas"],result["downloads"])
