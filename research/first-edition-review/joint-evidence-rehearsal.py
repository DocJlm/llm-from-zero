"""Compare the staged local site with its ordinary build, including the math spans."""
from importlib import import_module
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from part17_reader_zip import ROOT,HERE,digest,read,write

stage = import_module("joint-evidence-stage")
probes = import_module("search-parts-rehearsal")
review = probes.review
deploy = probes.deploy
stem = stage.STEM


def negative():
    # The three sets have identical counts and byte totals. No staged file is changed.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        path = root/"甲.html"
        path.write_bytes(b"AB")
        a = stage.tree(root)
        path.write_bytes(b"AC")
        b = stage.tree(root)
        path.rename(root/"乙.html")
        c = stage.tree(root)
        assert all(r["files"]==1 and r["bytes"]==2 for r in (a,b,c))
        assert len({r["sha256"] for r in (a,b,c)})==3
        return dict(original=a,edited=b,renamed=c)


def files(work,receipt):
    baseline = read(HERE/(stem+"-build.json"))
    old = read(HERE/(stem+"-render.json"))
    assert receipt["regular"]==old["commit"]==baseline["commit"] and not receipt["uploaded"]
    for name,h in old["evidence"].items():
        assert digest(ROOT/name)==h, name
    site = review.verify_site(work/"pages")
    assert all(site[k]==old["site"][k] for k in ("checks","extra_sitemap","sitemap_urls"))
    def sections(root,asset):
        js = root/"assets/chunks"/asset["name"]
        assert digest(js)==asset["sha256"]
        return review.sections(js)
    targets = sections(work/"pages",site["search"])
    assert targets==sections(deploy.NORMAL,old["site"]["search"])
    assert len(targets)==len(set(targets))==old["targets"]["documents"]
    downloads = deploy.compare_downloads(work,baseline,receipt)
    assert downloads["site_bytes"]==receipt["site_bytes"]
    for package in read(review.ARCHIVE)["files"]:
        assert digest(deploy.NORMAL/package["path"])==package["sha256"]
    math = import_module("math-lean-ssr")
    total = 0
    for page in read(review.MATH)["files"]:
        path = "zh-cn/"+page["slug"]+".html"
        assert digest(deploy.NORMAL/path)==page["html_sha256"]
        def spans(folder):
            data=(folder/path).read_bytes().split(b"<main",1)[1].split(b"</main>",1)[0]
            return list(math.scan(data))
        before = spans(deploy.NORMAL)
        assert before==spans(work/"pages"),path
        total += len(before)
    assert total == old["math"]["formulas"]
    return dict(commit=receipt["commit"],site=site,documents=len(targets),math_spans=total,
                downloads=downloads,negative=negative(),
                scope="普通构建与预演版逐页比较链接、数学片段和搜索目标。站内与独立 ZIP 对照文件名与摘要。反例只改临时目录。")


def summary(work,receipt):
    paths = [HERE/(stem+"-"+k+".json") for k in ("stage","ui","files","pages","render","index")]
    _,ui,stored,queries,normal,index = map(read,paths)
    assert all(r["commit"]==receipt["commit"] for r in (ui,stored,queries))
    assert stored["site"]["search"]==queries["asset"]
    assert queries["documents"]==stored["documents"]==normal["targets"]["documents"]
    assert queries["probes"]==len(queries["checks"])==normal["queries"]
    assert queries["terms"]==index["terms"]
    assert queries["checker"]==digest(HERE/"search-parts-pages.mjs")
    assert queries["changedTop16"]==[r["query"] for r in queries["checks"] if not r["top16"]]
    assert len(queries["resources"])==queries["parts"]
    for r in queries["resources"]:
        assert digest(work/"pages"/r["fileName"])==r["sha256"]
    for kind in ("search","routes"):
        script=HERE/("pages-rehearsal-"+kind+".js")
        assert digest(script)==ui[kind]["script"] and digest(script.with_suffix(".py"))==ui[kind]["driver"]
        assert [(r["width"],r["theme"]) for r in ui[kind]["runs"]]==[(320,"dark"),(360,"light"),(1280,"light")]
        for run in ui[kind]["runs"]:
            assert not run["errors"]
            if kind=="routes":
                assert not run["external"] and run["verified"]==70 and run["client"]==run["direct"]
                assert run["download_sha256"]==digest(deploy.NORMAL/"labs/math-ml/math-ml-v1.zip")
            else:
                assert len(run["hits"])==2
    paths.extend([Path(__file__),Path(stage.__file__),Path(probes.__file__),Path(deploy.__file__),
                  Path(review.__file__),HERE/"math-lean-ssr.py",HERE/"search-parts-pages.mjs",
                  ROOT/"scripts/pages-downloads.json",ROOT/"scripts/stage-pages.mjs",review.ARCHIVE])
    return dict(regular=receipt["regular"],staged=receipt["commit"],uploaded=False,trees=receipt["trees"],
                pages=stored["site"]["checks"]["page_count"],math=stored["math_spans"],
                documents=queries["documents"],queries=queries["probes"],parts=queries["parts"],
                changed_top16=queries["changedTop16"],postings=queries["postings"],terms=queries["terms"],
                viewports=[r["width"] for r in ui["routes"]["runs"]],
                downloads={k:v for k,v in stored["downloads"].items() if k!="routes"},
                evidence={p.relative_to(ROOT).as_posix():digest(p) for p in paths},
                scope="本地预演。复核两棵目录树的摘要和指定输入的 Git 对象。未上传、启用 Pages 或从外部下载预留附件。")


if __name__=="__main__":
    assert __debug__
    root=Path(sys.argv[2]).resolve(strict=True)
    mode=sys.argv[3]
    receipt=stage.verify(root)
    if mode=="ui":
        result=probes.browser(receipt)
    else:
        result={"files":files,"summary":summary}[mode](root,receipt)
    write(HERE/(stem+"-"+mode+".json"),result)
    print(mode, result.get("documents"), result.get("changed_top16"), result.get("math_spans"))
