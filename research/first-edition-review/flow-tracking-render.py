"""Join the archived endpoint, application and site checks for the Lab111 tracking change."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import ROOT,HERE,digest,read,write

anchors=import_module("reading-position-render")
review=anchors.review
stem="flow-tracking"


def verify():
    files=[HERE/(stem+s+".json") for s in ("-test","-build","-before","-after","-faults","-index","-data")]
    tests,build,before,after,faults,index,points=map(read,files)
    files.extend(HERE/(stem+"-"+k+"-widths.json") for k in ("old","new"))
    original,final=map(read,files[-2:])
    assert original["commit"]=="4cd741afdd64e537a168d84822cc90e4eb35d5bb"
    assert final["commit"]==build["commit"]
    for sample in (original,final):
        assert sample["script"]==digest(HERE/(stem+"-widths.js"))
        assert [(r["viewport"],r["font"]) for r in sample["cases"]]==[
            (w,f"{n}px") for w in (320,360,1280) for n in range(16,23)]
    def issues(row):
        return bool(row["viewport"]!=row["doc"] or row["off"] or row["labelLines"]!=1)
    assert sum(map(issues,original["cases"]))==13 and not any(map(issues,final["cases"]))
    old=read(HERE/"part12-recompute-render.json")
    assert tests["commit"]==build["commit"]==after["commit"]==faults["commit"]
    assert tests["exit"]==tests["fail"]==tests["skipped"]==build["exit"]==0 and tests["pass"]==606
    assert before["commit"]==old["commit"] and before["observed"]["retry"]==0
    assert before["observed"]["worst"]==["63","2427"]
    for name,rec in [("before",before),("after",after),("faults",faults)]:
        assert rec["script"]==digest(HERE/(stem+"-"+name+".js"))
    assert after["driver"]==faults["driver"]==digest(HERE/(stem+".py"))
    assert points["runner"]==digest(HERE/(stem+"-data.py"))
    assert points["previous_checker"]==digest(HERE/"part16-lab111-points-reader.py")
    assert points["document"]==digest(ROOT/"docs/zh-cn/course/16-multimodal/flow-matching.md")
    assert points["groups"]==120 and points["outside"]==94 and points["full"]["slots"]==307200
    for name,h in points["public"].items():
        assert digest(ROOT/"docs/public/labs/flow-points"/name)==digest(anchors.dist/"labs/flow-points"/name)==h
    assert [v["width"] for v in after["views"]]==[320,360,1280]
    for v in after["views"]:
        assert v["download_sha256"]==points["archive"] and not v["errors"]
        assert v["groups"]==120 and v["modes"]==2 and v["checks"]==247
        assert [r["slot"] for r in v["audit"]]==["63","63","63","0","255",None,"63"]
        assert all(digest(ROOT/"output/playwright"/stem/name)==h for name,h in v["screens"].items())
    states=faults["observed"]
    assert not states["errors"] and states["reselected"] and states["reason"]
    assert {r["fault"] for r in states["failures"] if r["recovered"]}=={
        "duplicate","bad-pin","other-set","bad-coordinate","broken","404"}
    assert index["checker"]==digest(HERE/"split-ties-index.mjs")
    assert index["priorChecks"]==422 and len(index["hits"])==12 and all(0<h["rank"]<=16 for h in index["hits"])
    site=review.verify_site(anchors.dist)
    assert site["checks"]==old["site"]["checks"]
    assert all(site[k]==old["site"][k] for k in ("sitemap_urls","extra_sitemap"))
    asset=read(review.SEARCH)["asset"]
    assert index["asset"]==asset and all(asset[k]==v for k,v in site["search"].items())
    math=read(review.MATH)
    assert dict(old["math"],formulas=old["math"]["formulas"]+13)=={k:v for k,v in math.items() if k!="files"}
    import subprocess,json
    prior=json.loads(subprocess.check_output(["git","show","b9112ab2b:"+review.MATH.relative_to(ROOT).as_posix()],cwd=ROOT))
    def counts(m):
        return {r["slug"]:(r["formulas"],r["display"]) for r in m["files"]}
    expected=counts(prior)
    slug="course/16-multimodal/flow-matching"
    n,display=expected[slug]
    expected[slug]=(n+13,display)
    assert counts(math)==expected
    targets=anchors.verify_index(asset,math,old["targets"]["documents"])
    assert targets==old["targets"]
    archive=read(review.ARCHIVE)
    assert digest(review.ARCHIVE)==old["evidence"][review.ARCHIVE.relative_to(ROOT).as_posix()] and not archive["missing"]
    assert next(r for r in archive["files"] if r["path"].endswith("/flow-points.zip"))["sha256"]==points["archive"]
    checks=[*files,review.SEARCH,review.MATH,review.ARCHIVE,Path(anchors.__file__),Path(__file__)]
    return dict(commit=build["commit"],baseline=before["commit"],site=site,tests=tests["pass"],targets=targets,
                parts=index["parts"],queries=index["priorChecks"]+len(index["hits"]),
                math={k:v for k,v in math.items() if k!="files"},downloads=old["downloads"],
                rendered_states=sum(v["checks"] for v in after["views"]),width_checks=dict(before=13,after=0,total=21),
                evidence={f.relative_to(ROOT).as_posix():digest(f) for f in checks},
                scope="第 1615 节普通构建，三种模拟视口、实际下载与浏览器响应替换复验。未重新积分、训练、分包预演或上线。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["site"]["checks"],result["targets"],result["rendered_states"],result["queries"])
