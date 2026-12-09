"""Cross-check the MiniMax Speech reader path against the current production metadata."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from part17_reader_zip import ROOT,HERE,read,write,digest

catalog=ROOT/"docs/.vitepress/theme/data/catalog.json"
slug="speech-language-weights"
prod=import_module("production-links-20261209")
family=import_module("family-sources-20261209")


def verify():
    pages=read(catalog)
    idx={p["id"]:p for p in pages}
    model,paper,lab="model-minimax-speech","paper-minimax-speech","lab-reference-voice"
    for i in [model,paper,lab]:
        assert {model,paper,lab}-{i}<=set(idx[i]["related"])
    build=read(HERE/(slug+"-build.json"))
    tests=read(HERE/(slug+"-test.json"))
    panels=read(HERE/(slug+"-panels.json"))
    assert tests["commit"]==build["commit"]==panels["commit"]
    assert build["exit"]==tests["exit"]==tests["fail"]==tests["skipped"]==0
    assert tests["pass"]==549
    sources=read(HERE/(slug+".json"))
    assert sources["dataset_revision"] in idx[paper]["sources"][1]["url"]
    assert idx[paper]["originalUrl"]=="https://arxiv.org/abs/2505.07916v1"
    assert all(digest(ROOT/".references/minimax-speech-primary-v1"/file)==h for file,h in sources["pins"].items())
    form=Counter()
    missing=[]
    for p in pages:
        if p["kind"] not in ("model","paper"):
            continue
        assert p["sourceChecked"] and p["sources"]
        if p["kind"]=="paper":
            form[family.classify(p)[0]]+=1
        other="paper" if p["kind"]=="model" else "model"
        if not any(idx[i]["kind"]==other for i in p["related"]):
            missing.append(p["id"])
    assert sum(form.values())==129 and not form["unmatched"]
    old=read(HERE/"family-sources-20261209.json")
    assert set(old["no_related_counterpart"])-{model}==set(missing)
    checks=prod.check()
    checks["build"]=build["commit"]
    assert checks["catalog"]==panels["catalog_sha256"]==digest(catalog)
    assert not checks["mismatches"] and not checks["unresolved_body_targets"] and not checks["sources_empty"]
    assert checks["checked"]["source_entries"]==panels["panel_entries"]==1989
    assert panels["panels"]==checks["page_count"]-checks["kinds"]["navigation"]==499
    for key in [model,paper,lab,"navigation-papers"]:
        html=(prod.DIST/"zh-cn"/(idx[key]["slug"]+".html")).read_text("utf8")
        main=html.split("<main ",1)[1].split("</main>",1)[0]
        assert ("speech-weights" in main if key==paper else "minimax-speech" in main)
        if key==paper:
            assert main.count('class="check-question"')==6
            assert all(token in main for token in ("2.00%","7.33%","1.293","7.176","0.1315","276"))
    return dict(links=checks,runner=digest(Path(__file__)),source_forms=form,
                remaining_no_related_counterpart=missing,scope="正文、来源、页面路径与 related 字段。无对应 related 不等于没有正文入口。未据此判定外站可达性或更新日期。")


if __name__=="__main__":
    assert __debug__
    report=verify()
    write(Path(__file__).with_suffix(".json"),report)
    print(report["source_forms"],report["links"]["checked"],report["links"]["body_local_links"])
