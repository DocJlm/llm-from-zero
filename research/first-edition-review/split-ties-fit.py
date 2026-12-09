"""Reconcile the before/after text geometry, repeated browser exercises and local package."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

stage = import_module("split-ties-fit-build")
review = import_module("pages-rehearsal-verify")
deploy = review.deploy


def verify_files(folder):
    baseline = read(HERE/"split-ties-build.json")
    receipt = read(HERE/"split-ties-fit-stage.json")
    stage.confirm(baseline["commit"], receipt["commit"])
    assert receipt["regular"] == baseline["commit"]
    assert receipt["runner"] == digest(Path(stage.__file__)) and receipt["uploaded"] is False
    assert digest(folder/"manifest.json") == receipt["manifest_sha256"]
    old = read(HERE/"split-ties-render.json")
    site = review.verify_site(folder/"pages")
    assert all(site[k]==old["site"][k] for k in ("checks","extra_sitemap","sitemap_urls"))
    def sections(root,asset):
        js = root/"assets/chunks"/asset["name"]
        assert digest(js) == asset["sha256"]
        return review.sections(js)
    targets = sections(folder/"pages",site["search"])
    assert targets == sections(deploy.NORMAL,old["site"]["search"])
    assert len(targets) == len(set(targets)) == old["targets"]["documents"]
    downloads = deploy.compare_downloads(folder,baseline,receipt)
    assert downloads["site_bytes"] == receipt["site_bytes"]
    for package in read(review.ARCHIVE)["files"]:
        assert digest(deploy.NORMAL/package["path"]) == package["sha256"]
    return dict(commit=receipt["commit"],site=site,documents=len(targets),downloads=downloads,
                scope="本地预演。以站点输入仅有一处组件样式改动为前提，逐页核对正文链接、小节和公式数量，逐文件复核站内及预留下载包。")


def summary(folder):
    keys = ["render","before","after","fit-test","fit-stage","fit-files","fit-ui","fit-pages"]
    paths = [HERE/f"split-ties-{k}.json" for k in keys]
    old,before,after,tests,receipt,files,ui,index = map(read,paths)
    assert old["commit"] == before["commit"] == receipt["regular"]
    assert all(r["commit"] == receipt["commit"] for r in (tests, after, files, ui, index))
    assert tests["runner"]==receipt["runner"]==digest(Path(stage.__file__))
    assert tests["pass"]==600 and all(tests[k]==0 for k in ("exit","fail","skipped","cancelled"))
    assert receipt["uploaded"] is False and digest(folder/"manifest.json")==receipt["manifest_sha256"]
    assert all(after[k]==before[k] for k in ("browser","script","driver"))
    assert after["driver"]==ui["caller"]==digest(HERE/"split-ties-lines.py")
    assert after["script"]==digest(HERE/"split-ties-lines.js")
    assert len(before["samples"])==len(after["samples"])==147
    assert all(a[:3] == b[:3] for a,b in zip(before["samples"],after["samples"],strict=True))
    for report in (before,after):
        assert report["wrapped"] == sum(row[4]!="111111" for row in report["samples"])
        assert report["overflow"] == sum(row[5] for row in report["samples"]) == 0
        assert not report["errors"]
    assert before["wrapped"]>0 and not after["wrapped"]
    assert ui["runner"]==digest(HERE/"split-ties.py") and ui["script"]==digest(HERE/"split-ties.js")
    for a,b in zip(read(HERE/"split-ties.json")["runs"],ui["runs"],strict=True):
        assert all(a[k]==b[k] for k in a if k!="shots")
        assert not b["errors"] and set(b["seen"])==set(range(1,141))
        for tag,run in [("split-ties",a),("split-ties-fit",b)]:
            for shot,h in run["shots"].items():
                assert digest(ROOT/"output/playwright"/tag/shot)==h
    assert index["checker"]==digest(HERE/"search-parts-pages.mjs")
    assert index["asset"]==files["site"]["search"]
    assert index["documents"]==files["documents"]==old["targets"]["documents"]
    assert index["probes"]==len(index["checks"])==old["queries"]
    assert index["parts"]==len(index["resources"])
    for asset in index["resources"]:
        assert digest(folder/"pages"/asset["fileName"])==asset["sha256"]
    assert index["changedTop16"] == [r["query"] for r in index["checks"] if not r["top16"]]
    return dict(regular=old["commit"],staged=receipt["commit"],uploaded=False,tests=tests["pass"],
                samples=len(after["samples"]),wrapped=[before["wrapped"],after["wrapped"]],
                viewports=[r["width"] for r in ui["runs"]],states_per_viewport=140,
                documents=files["documents"],probes=index["probes"],parts=index["parts"],
                changed_top16=index["changedTop16"],
                downloads={k:v for k,v in files["downloads"].items() if k!="routes"},
                evidence={p.name:digest(p) for p in [*paths,Path(__file__),Path(deploy.__file__),
                                                    Path(review.__file__),HERE/"split-ties.json",review.ARCHIVE]},
                scope="比较普通版和本地分包版。只验证指定视口、字号和浏览器。按钮断行按每组至少一枚按钮超过一行计。预留地址没有上传或联网下载。")


if __name__=="__main__":
    assert __debug__
    folder=Path(sys.argv[1]).resolve(strict=True)
    assert folder.parent == (ROOT/"tmp").resolve() and folder.name.startswith("pages-")
    mode=sys.argv[2]
    result={"files":verify_files,"summary":summary}[mode](folder)
    write(HERE/f"split-ties-fit-{mode}.json",result)
    print(mode,result["documents"],result.get("wrapped"),result.get("changed_top16"),
          {k:v for k,v in result["downloads"].items() if k!="routes"})
