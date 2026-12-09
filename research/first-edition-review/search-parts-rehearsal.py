"""Exercise local navigation and downloads in the latest rehearsal, preserving older receipts."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

stage = import_module("search-parts-stage")
review = import_module("pages-rehearsal-verify")
deploy = review.deploy


def folder():
    result = Path(sys.argv[2]).resolve(strict=True)
    assert result.parent == (ROOT/"tmp").resolve() and result.name.startswith("pages-")
    assert digest(result/"manifest.json") == read(HERE/"search-parts-stage.json")["manifest_sha256"]
    return result


def browser(receipt):
    report = {}
    for kind in ("search","routes"):
        ui = import_module("pages-rehearsal-" + kind)
        previous = read(ui.SCRIPT.with_suffix(".json"))
        assert digest(ui.SCRIPT) == previous["script"]
        runs = [ui.check(width,theme) for width,theme in [(320,"dark"),(360,"light"),(1280,"light")]]
        assert len(runs) == 3
        report[kind] = dict(script=digest(ui.SCRIPT),driver=digest(Path(ui.__file__)),runs=runs,
                            same_as_initial=runs == previous["runs"])
    return dict(commit=receipt["commit"], **report,
                scope="仅本地 4268 端口。三种视口从搜索结果打开两处正文，经目录进入 Lab10，逐项核对 70 种分法并下载第三编包。只检查预留附件地址，无上传或外部下载。")


def files(receipt):
    work = folder()
    base = read(HERE/"search-parts-build.json")
    regular = read(HERE/"search-parts-render.json")
    assert regular["commit"] == base["commit"] == receipt["regular"]
    assert receipt["same_inputs"] == stage.INPUTS
    stage.confirm(base["commit"], receipt["commit"])
    assert digest(Path(stage.__file__)) == receipt["script"] and receipt["uploaded"] is False
    dist = work/"pages"
    site = review.verify_site(dist)
    assert all(regular["site"][k] == site[k] for k in ("checks","sitemap_urls","extra_sitemap"))
    def ids(root,info):
        path = root/"assets/chunks"/info["search"]["name"]
        assert digest(path) == info["search"]["sha256"]
        return review.sections(path)
    normal = ids(deploy.NORMAL,regular["site"])
    assert normal == ids(dist,site) and len(normal) == len(set(normal)) == regular["targets"]["documents"]
    data = deploy.compare_downloads(work,base,receipt)
    assert data["site_bytes"] == receipt["site_bytes"]
    archive = read(review.ARCHIVE)
    for package in archive["files"]:
        assert digest(deploy.NORMAL/package["path"]) == package["sha256"]
    assert data["checked_zip_targets"] == len(archive["files"])
    return dict(commit=receipt["commit"],site=site,search_sections=len(normal),downloads=data,
                scope="逐页核链接、中文页面标识及公式数量。比对当前 ZIP 在普通构建、预演站和本地附件目录中的对应文件。独立复核站点目录大小和清单。")


def final(receipt):
    work = folder()
    records = {name:HERE/("search-parts-"+name+".json") for name in ("stage","ui","files","pages","render","index")}
    ui,site,search = [read(records[name]) for name in ("ui","files","pages")]
    assert ui["commit"] == site["commit"] == search["commit"] == receipt["commit"]
    assert search["checker"] == digest(HERE/"search-parts-pages.mjs")
    assert site["site"]["search"] == search["asset"]
    assert site["search_sections"] == search["documents"]
    regular = read(records["index"])
    assert search["terms"] == regular["terms"] and len(search["checks"]) == search["probes"] == regular["probes"]
    assert search["parts"] == len(search["resources"])
    for resource in search["resources"]:
        assert digest(work/"pages"/resource["fileName"]) == resource["sha256"]
    for kind in ("search","routes"):
        script = HERE/("pages-rehearsal-"+kind+".js")
        assert digest(script) == ui[kind]["script"] and digest(script.with_suffix(".py")) == ui[kind]["driver"]
        assert len(ui[kind]["runs"]) == 3
        for run in ui[kind]["runs"]:
            assert not run["errors"]
            if kind=="routes":
                assert not run["external"] and run["verified"] == 70 and run["client"] == run["direct"]
            else:
                assert len(run["hits"]) == 2
    return dict(regular=receipt["regular"],staged=receipt["commit"],uploaded=receipt["uploaded"],
                tested_inputs=receipt["same_inputs"],search_groups=search["parts"],queries=search["probes"],
                changed_top16=search["changedTop16"],downloads={k:v for k,v in site["downloads"].items() if k!="routes"},
                evidence={p.name:digest(p) for p in [*records.values(),Path(__file__),review.ARCHIVE,
                         Path(deploy.__file__), Path(review.__file__)]},
                scope="两次构建的指定输入经 Git 比较一致。测试数沿用普通版记录，预演另查静态文件、HTTP 分组响应和浏览器操作。未发布。")


if __name__ == "__main__":
    assert __debug__
    receipt = read(HERE/"search-parts-stage.json")
    folder()
    mode = sys.argv[3]
    report = {"ui":browser,"files":files,"summary":final}[mode](receipt)
    write(HERE/("search-parts-"+mode+".json"),report)
    print(mode,report.get("search_sections"),report.get("changed_top16"),
          {k:v for k,v in report.get("downloads",{}).items() if k!="routes"})
