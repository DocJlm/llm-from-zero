"""Compare compiled styles on both articles and check the final production release locally."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import ROOT,HERE,read,write,digest

def check():
    tests,build,panels,before,after=[read(HERE/("dark-labs-"+k+".json")) for k in ("test","build","panels","before","after")]
    assert build["commit"]==tests["commit"]==panels["commit"]==after["build"]
    assert build["exit"]==tests["exit"]==tests["fail"]==tests["skipped"]==0 and tests["pass"]==552
    assert before["build"]==read(HERE/"speech-language-weights-build.json")["commit"]
    def by_mode(snapshot,theme):
        view,=[r for r in snapshot["rows"] if r["theme"]==theme]
        return {(p["url"],r["mode"]):(r["accent"],r["wash"]) for p in view["rows"] for r in p["modes"]}
    light=by_mode(before,"light")
    dark=by_mode(after,"dark")
    assert len(light)==len(dark)==15 and light==by_mode(before,"dark")==by_mode(after,"light")
    assert all(dark[k][0]!=v[0] and dark[k][1]!=v[1] for k,v in light.items())
    links=import_module("production-links-20261209").check()
    links["build"]=build["commit"]
    previous=read(HERE/"speech-language-weights-links.json")["links"]
    assert {k:v for k,v in links.items() if k!="build"}=={k:v for k,v in previous.items() if k!="build"}
    assert panels["panel_entries"]==links["checked"]["source_entries"]==1989
    assert panels["panels"]==499 and panels["catalog_sha256"]==links["catalog"]
    qa=ROOT/"research/proof-pages-v1"
    files=[qa/"production-search.json",qa/"production-math.json",
           ROOT/"research/reader-archive-audit-v1/production-downloads.json"]
    search,math,zips=map(read,files)
    assert search["indexedArticles"]==499 and search["indexedNavigation"]==7 and not search["missing"]
    assert math["pages"]==506 and math["formulas"]==19980
    assert zips["archives"]==147 and not zips["missing"]
    return dict(before=before["build"],after=after["build"],dark_modes_changed=len(dark),
                light_modes_equal=len(light),links=links,tests=tests["pass"],reports={f.name:digest(f) for f in files},
                scope="两页 15 个实例，360px 两种主题。比较组件根节点的强调色、浅色底变量及页宽。未检查每个绘制元素或所有控件。")


if __name__=="__main__":
    assert __debug__
    result=check()
    print(result["after"],result["tests"],result["dark_modes_changed"],result["links"]["checked"])
    write(Path(__file__).with_suffix(".json"),result)
