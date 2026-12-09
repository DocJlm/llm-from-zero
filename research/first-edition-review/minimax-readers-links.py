"""Inspect production pages, reader paths and source panels for both readings."""
from collections import Counter
from importlib import import_module
from pathlib import Path
import re
from part17_reader_zip import ROOT,HERE,read,write,digest

prod=import_module("production-links-20261209")
family=import_module("family-sources-20261209")


def inspect():
    tests,build,panels=[read(HERE/("minimax-readers-"+name+".json")) for name in ("test","build","panels")]
    assert tests["commit"]==build["commit"]==panels["commit"]
    assert build["exit"]==tests["exit"]==tests["fail"]==tests["skipped"]==0 and tests["pass"]==557
    checks=prod.check()
    checks["build"]=build["commit"]
    assert not checks["sources_empty"] and not checks["mismatches"] and not checks["unresolved_body_targets"]
    assert checks["catalog"]==panels["catalog_sha256"]==digest(prod.CATALOG)
    assert checks["checked"]["source_entries"]==panels["panel_entries"]==2004
    assert panels["panels"]==checks["page_count"]-checks["kinds"]["navigation"]==501
    pages=read(prod.CATALOG)
    idx={p["id"]:p for p in pages}
    kinds=Counter()
    remaining=[]
    for p in pages:
        if p["kind"] not in ("paper","model"):
            continue
        if p["kind"]=="paper":
            kinds[family.classify(p)[0]]+=1
        assert p["sourceChecked"] and p["sources"]
        other="paper" if p["kind"]=="model" else "model"
        if not any(idx[i]["kind"]==other for i in p["related"]):
            remaining.append(p["id"])
    assert sum(kinds.values())==131 and not kinds["unmatched"]
    assert not any(idx[k]["kind"]=="model" for k in remaining)
    previous=read(HERE/"speech-language-weights-links.json")["remaining_no_related_counterpart"]
    assert set(remaining)==set(previous)-{"model-minimax-h3","model-minimax-music3"}
    def html(i):
        page=(prod.DIST/"zh-cn"/(idx[i]["slug"]+".html")).read_text("utf8")
        return re.search(r'<main\b[^>]*>(.*?)</main>',page,re.S)[1]
    routes=[]
    for stem,lab,n,widget,clues in [
        ("minimax-h3","av-layout",6,"frame-grid",["240 帧","243 帧","10.125","255","192","238"]),
        ("minimax-music3","music-hierarchy",9,"storage",["2,431,905,920","11,741,745,387","8,584,475,648","1,012"])]:
        p,m,l="paper-"+stem,"model-"+stem,"lab-"+lab
        for start in (m,p,l):
            other={p,m,l}-{start}
            assert other<=set(idx[start]["related"])
            routes.append(dict(page=start,links=sorted(other)))
        assert "papers/"+stem in html(m) and "papers/"+stem in html(l)
        assert stem in html("navigation-papers")
        body=html(p)
        assert len(idx[p]["sources"])==n and all(c in body for c in clues)
        assert body.count('class="check-question"')==6 and f'class="{widget}"' in body
        assert "models/"+stem in body and "labs/"+lab in body
    assert read(HERE/"minimax-readers-frames.json")["reader"]==digest(ROOT/"docs/.vitepress/theme/utils/h3-frame-grid.mjs")
    assert read(HERE/"music3-model-inventory.json")["components"]==read(ROOT/"docs/.vitepress/theme/data/music3-weights.json")["components"]
    return dict(links=checks,source_forms=kinds,routes=routes,remaining_no_related_counterpart=remaining,
                runner=digest(Path(__file__)),scope="静态路径、来源面板、可见题数与首屏算例，未验证全部外部链接的实时性。相关区单向缺项不代表正文缺项。")


if __name__=="__main__":
    assert __debug__
    result=inspect()
    write(Path(__file__).with_suffix(".json"),result)
    s=result["links"]
    print(result["source_forms"],len(result["remaining_no_related_counterpart"]),s["checked"],s["body_local_links"],s["local_fragments"])
