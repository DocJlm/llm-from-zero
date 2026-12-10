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


def check(cli, stem=STEM):
    if stem == STEM:
        previous, frozen = "reader-inputs", "0dc6c87c3"
        expected = ["one-projection","predict-next-card","six-times-em","six-times-em"]
        formula_pages = ["dot-products-linear-maps","random-variables-and-distributions","regularization-and-early-stopping"]
        sources, headings = 6, 3
    elif stem == "budget-replay":
        previous, frozen = "deeper-math", "e9ebd33a0"
        expected = ["reopen-prediction","one-size-many-points","one-size-many-points"]
        formula_pages = ["scaling-laws"]
        sources, headings = 1, 2
    elif stem == "batch-curvature":
        previous, frozen = "budget-replay", "5821b9924"
        expected = ["batch-curvature","batch-curvature","one-projection"]
        formula_pages = ["linear-regression-gradient-descent"]
        sources, headings = 1, 1
    else:
        raise ValueError(stem)
    build, tests, index = [read(HERE/(stem+s+".json")) for s in ("-build","-test","-index")]
    assert build["commit"] == tests["commit"] and build["exit"] == tests["exit"] == 0
    assert tests["pass"] == 618 and tests["fail"] == tests["skipped"] == 0
    old = read(HERE/(previous+"-render.json"))
    hits = index["hits"][-len(expected):]
    assert all(h["id"].endswith("#"+a) and 1<=h["rank"]<=16 for h,a in zip(hits,expected,strict=True))
    queries = index["priorChecks"]+len(index["hits"])
    assert queries == old["queries"]+len(expected) and index["checker"] == digest(HERE/"split-ties-index.mjs")
    site = review.verify_site(anchors.dist)
    assert site["checks"]["checked"]["source_entries"] == old["site"]["checks"]["checked"]["source_entries"]+sources
    assert index["asset"] == read(review.SEARCH)["asset"]
    assert all(index["asset"][k]==v for k,v in site["search"].items())

    def baseline(path):
        # The earlier build was recorded before the acceptance files were committed.
        name=path.relative_to(ROOT).as_posix()
        raw=subprocess.check_output(["git","show",frozen+":"+name],cwd=ROOT)
        assert sha256(raw).hexdigest()==old["evidence"][name]
        return json.loads(raw)

    math=read(review.MATH)
    prev={r["slug"]:r for r in baseline(review.MATH)["files"]}
    assert set(prev)=={r["slug"] for r in math["files"]}
    delta={r["slug"]:r["formulas"]-prev[r["slug"]]["formulas"] for r in math["files"]
           if r["formulas"]!=prev[r["slug"]]["formulas"]}
    assert sorted(v.rsplit("/",1)[-1] for v in delta)==formula_pages and min(delta.values())>0
    targets=anchors.verify_index(index["asset"],math,old["targets"]["documents"]+headings)
    assert not targets["missing"] and not targets["multiple"]
    downloads=read(review.ARCHIVE)
    extra_files=[]
    links=[]
    if stem == STEM:
        pack=read(HERE/"deeper-math-pack.json")
        added="labs/math-deeper/math-deeper-v1.zip"
        original=baseline(review.ARCHIVE)
        assert [r for r in downloads["files"] if r["path"]!=added]==original["files"]
        [new]=[r for r in downloads["files"] if r["path"]==added]
        assert new["sha256"]==pack["sha256"]==digest(ROOT/pack["file"])
        links=new["from_pages"]
        assert len(links)==4 and new["bytes"]==pack["bytes"]
        extra_files += [ROOT/pack["file"], HERE/(stem+"-pack.json"), HERE/(stem+"-pack.py")]
    elif stem == "budget-replay":
        assert downloads == baseline(review.ARCHIVE)
        source=read(HERE/(stem+"-source.json"))
        course=ROOT/"docs/zh-cn/course"
        selected=[course/"03-math-ml/multiclass-softmax-cross-entropy.md",course/"09-modern-architectures/scaling-laws.md",
                  ROOT/"research/reading/scaling-trace-20261210.py",ROOT/"research/reading/scaling-trace-20261210.json"]
        assert all(digest(p)==source["source"][p.name] for p in selected)
        extra_files += [*selected,HERE/(stem+"-source.json"),HERE/(stem+"-source.py"),HERE/"classifier-readback.json"]
    else:
        assert downloads == baseline(review.ARCHIVE)
        source_file = HERE / (stem + "-source.py")
        reference = read(source_file.with_suffix(".json"))
        assert json.loads(subprocess.check_output([sys.executable,"-B","-X","utf8",str(source_file)])) == reference
        course = ROOT / "docs/zh-cn/course/03-math-ml"
        extra_files += [source_file,source_file.with_suffix(".json"),course/"linear-regression-gradient-descent.md",
                        course/"dot-products-linear-maps.md",ROOT/"docs/.vitepress/theme/components/CardProjectionLab.vue"]
    ui=import_module("kimi-sparse").exercise(cli,HERE/(stem+".js"))
    assert not ui["errors"] and [r["width"] for r in ui["runs"]]==[320,390,1280]
    if stem == STEM:
        for row in ui["runs"]:
            assert row["sections"][-1]["download"]=={"bytes":pack["bytes"],"sha256":pack["sha256"]}
    files=[HERE/(stem+s) for s in (".js","-build.json","-test.json","-index.json")]
    files.extend([Path(__file__),HERE/"kimi-sparse.py",HERE/"split-ties-index.mjs",review.SEARCH,
                  review.MATH,review.ARCHIVE,review.prod.CATALOG,*extra_files])
    return dict(commit=build["commit"],baseline=old["commit"],tests=tests["pass"],queries=queries,hits=hits,
                parts=index["parts"],targets=targets,site=site,math={k:v for k,v in math.items() if k!="files"},
                additional_formulas=delta,downloads=downloads["archives"],new_links=links,browser=ui,
                evidence={p.relative_to(ROOT).as_posix():digest(p) for p in files})


if __name__=="__main__":
    assert __debug__
    chosen=sys.argv[2] if len(sys.argv)>2 else STEM
    result=check(sys.argv[1],chosen)
    write(HERE/(chosen+"-render.json"),result)
    print(result["queries"],result["additional_formulas"],result["downloads"])
