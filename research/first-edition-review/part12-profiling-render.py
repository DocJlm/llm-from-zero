"""Check the Lab67 chapter, the two archived measurements and the ordinary build."""
from collections import Counter
from importlib import import_module
import json
from pathlib import Path
import subprocess
from part17_reader_zip import ROOT, HERE, read, write, digest

anchors = import_module("reading-position-render")
review = anchors.review
previous = "f7be6b35350a4c276669686b73273c56d7ae5758"
stem = "part12-profiling"
slug = "course/12-training-systems/training-profiling"


def baseline(path):
    return json.loads(subprocess.check_output(
        ["git", "show", previous+":"+path.relative_to(ROOT).as_posix()], cwd=ROOT))


def check_changes(math):
    current = read(review.prod.CATALOG)
    prior = baseline(review.prod.CATALOG)
    assert len(current) == len(prior) == 509
    (chapter, old), = [(a,b) for a,b in zip(current,prior) if a!=b]
    assert chapter["slug"] == slug and chapter["order"] == 1204
    assert chapter["code"] == "labs/67-training-profiling/run_lab.py"
    assert chapter["codeLink"].endswith("/blob/main/"+chapter["code"])
    assert len(chapter["sources"]) == 5 and chapter["sources"][2:] == old["sources"]
    assert chapter == dict(old,code=chapter["code"],codeLink=chapter["codeLink"],sources=chapter["sources"])
    def counts(record):
        return {r["slug"]:(r["formulas"],r["display"]) for r in record["files"]}
    expected = counts(baseline(review.MATH))
    assert expected[slug] == (33,15)
    expected[slug] = (42,16)
    assert counts(math) == expected
    return chapter


def verify():
    files = [HERE/(stem+s+".json") for s in ("-test","-build","-index","-data","")]
    tests, build, index, data, browser = map(read,files)
    assert tests["commit"] == build["commit"] == browser["commit"]
    assert tests["exit"] == tests["fail"] == tests["skipped"] == build["exit"] == 0
    assert tests["pass"] == 603
    assert data["runner"] == digest(HERE/(stem+"-data.py"))
    assert data["doc_sha256"] == digest(ROOT/"docs/zh-cn"/(slug+".md"))
    assert data["data"] == digest(ROOT/"docs/.vitepress/theme/data/training-rates.json")
    assert index["checker"] == digest(HERE/"split-ties-index.mjs")
    assert index["priorChecks"] == 422 and len(index["hits"]) == 6
    assert all(h["rank"] == 1 for h in index["hits"])
    assert browser["script"] == digest(HERE/(stem+".js")) and browser["driver"] == digest(HERE/(stem+".py"))
    assert [(r["width"],r["theme"]) for r in browser["runs"]] == [(320,"dark"),(360,"light"),(1280,"light")]
    math = read(review.MATH)
    chapter = check_changes(math)
    screens=[]
    for run in browser["runs"]:
        assert len(run["states"]) == 17 and not run["errors"]
        assert run["download_sha256"] == data["archive"] and len(run["shots"]) == 3
        assert run["links"] == [s["url"] for s in chapter["sources"]]
        for name,sha in run["shots"].items():
            assert digest(ROOT/"output/playwright"/stem/name) == sha
        seen = set()
        for state in run["states"]:
            assert not state["overflow"] and state["doc"][0] == state["doc"][1] == run["width"]
            assert not state["wide"] and min(state["controls"]) >= 43.9
            if state["open"]:
                seen.add((state["font"],state["selected"][0]))
        assert seen == {(str(i)+"px",s) for i in range(16,23) for s in ("reference","replay")}
        affected = Counter()
        for row in run["diagrams"]:
            current = row["production"]
            assert current["doc"] == run["width"]
            for b in current["blocks"]:
                assert b["overflow"] == "auto" and abs(b["full"]-b["visible"]-b["offset"]) <= 1
                affected[row["slug"]] += int(b["full"]>b["visible"])
        assert len(affected) == 5
        screens.append(dict(width=run["width"],cases=len(run["states"]),scrolling=dict(affected)))
    assert sum(screens[0]["scrolling"].values()) == 8
    old = read(HERE/"split-ties-render.json")
    site = review.verify_site(anchors.dist)
    normal = site["checks"]
    prior = old["site"]["checks"]
    assert normal["checked"] == dict(prior["checked"],source_entries=2018,code_links=284)
    assert all(normal[k] == prior[k] for k in ("kinds","page_count"))
    assert all(site[k] == old["site"][k] for k in ("sitemap_urls","extra_sitemap"))
    asset = read(review.SEARCH)["asset"]
    assert index["asset"] == asset and all(asset[k] == v for k,v in site["search"].items())
    assert math["formulas"] == old["math"]["formulas"]+9
    assert math["display_formulas"] == old["math"]["display_formulas"]+1
    targets = anchors.verify_index(asset,math,old["targets"]["documents"]+3)
    assert not targets["multiple"] and targets["routes"] == old["targets"]["routes"]
    archive = read(review.ARCHIVE)
    assert archive == baseline(review.ARCHIVE) and not archive["missing"]
    checks = [*files,review.SEARCH,review.MATH,review.ARCHIVE,Path(anchors.__file__),Path(__file__)]
    return dict(commit=build["commit"],baseline=previous,site=site,tests=tests["pass"],targets=targets,
                parts=index["parts"],queries=index["priorChecks"]+len(index["hits"]),screens=screens,
                math={k:v for k,v in math.items() if k!="files"},
                downloads={k:v for k,v in archive.items() if k!="files"},
                evidence={f.name:digest(f) for f in checks},
                scope="普通构建静态复核和三个 Chromium 模拟视口。切换记录与样本只测 1204，另验五页九段缩进文本。未复跑训练，未重新分包或上线。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["site"]["checks"],result["targets"],result["screens"],result["math"],result["downloads"]["archives"])
