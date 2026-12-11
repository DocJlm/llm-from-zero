"""Verify factuality counting exercises, replay the browser download and check search, routes and pages."""
from importlib import import_module
import json
import sys
from hashlib import sha256
import subprocess

from part17_reader_zip import ROOT,HERE,read,write,digest

NAME = "factuality-units"
base = import_module("answer-units")
stage = base.stage


def reset():
    stage.STEM = NAME
    stage.RECEIPT = HERE/(NAME+"-stage.json")


reset()


def catalog_review(folder):
    # Bind all pre-existing entries to the last reviewed catalog.
    model=import_module("model-source-links")
    original=subprocess.check_output(["git","show","b1bf15b3e:docs/.vitepress/theme/data/catalog.json"],cwd=ROOT)
    base=read(HERE/"adapter-reload-sources.json")
    assert sha256(original).hexdigest()==base["catalog"]
    old=json.loads(original)
    current=read(model.CATALOG)
    added=["model-gpt6-factuality","paper-gpt62-system-cards","lab-factuality-units"]
    assert [p for p in current if p["id"] not in added]==old
    assert sorted(p["id"] for p in current if p["id"] in added)==sorted(added)
    family,paper,lab=([p for p in current if p["id"]==key][0] for key in added)
    note=ROOT/"research/reading/gpt6-comparison-20261211.json"
    assert digest(note)=="b90184945e466b403158884272a4c4bcf1ca8c4c62c21d2d9fc2193267a60506"
    fresh=[dict(r["html"],outcome="html_title") for r in read(note)["records"].values()]
    assert all(r["status"]==200 and r["url"]==r["final"] and r["title"] for r in fresh)
    assert [v["url"] for v in family["sources"]]==[r["url"] for r in fresh]
    for p in [paper,lab]:
        assert all(v["url"] in {r["url"] for r in fresh} for v in p["sources"])
    stamp=digest(model.CATALOG)
    proof=read(HERE/"m4-cache-source-links.json")
    records=list(proof["records"])
    for name in ("nemotron-width","history-state","claude-repairs"):
        raw=HERE/(name+"-new-sources.json")
        assert digest(raw)==read(HERE/(name+"-sources.json"))["responses_sha256"]
        records.extend(read(raw))
    records.extend(fresh)
    assert len({r["url"] for r in records})==len(records)
    proof.update(records=records,urls=len(records),catalog_sha256=stamp)
    models=model.verify_rendered(folder,report=proof)
    assert models==dict(base["models"],model_pages=103,placements=428,public_urls=414)
    papers=read(HERE/"paper-original-links-20261211.json")
    for slug,file,expected in [
        ("papers/probe-controls","probe-storage-new-original.json",read(HERE/"probe-storage-sources.json")["new_public_response"]),
        ("papers/deepseek-v32","dsa-reader-paper-deepseek-v32.json",read(HERE/"dsa-reader-sources.json")["paper_responses"]["paper-deepseek-v32"]),
        ("papers/swe-test-scope","claude-repairs-paper-swe-test-scope.json",read(HERE/"claude-repairs-sources.json")["paper_responses"]["paper-swe-test-scope"])]:
        assert digest(HERE/file)==expected
        article=read(HERE/file)
        p,=[v for v in old if v["slug"]==slug]
        assert article["status"]==200 and article["url"]==p["originalUrl"] and p["originalTitle"] in article["title"]
        papers["records"].append(dict(article,papers=[dict(slug=slug,link=article["url"],title=p["originalTitle"])]))
    article,=[r for r in fresh if r["url"]==paper["originalUrl"]]
    assert paper["originalTitle"] in article["title"]
    papers["records"].append(dict(article,papers=[dict(slug=paper["slug"],link=article["url"],title=paper["originalTitle"])]))
    assert len({p["url"] for p in papers["records"]})==len(papers["records"])==base["paper_urls"]+1
    papers.update(catalog_sha256=stamp,pages=base["papers"]+1,urls=base["paper_urls"]+1)
    rendered=import_module("paper-original-links").rendered(folder,papers)
    assert rendered["directory_cards"]==papers["pages"] and rendered["article_links"]==dict(base["links"],exact=122)
    return dict(catalog=stamp,previous_receipt=digest(HERE/"adapter-reload-sources.json"),
                added=added,model_and_paper_responses=digest(note),models=models,papers=papers["pages"],
                paper_urls=papers["urls"],links=rendered["article_links"])


def sources(folder,mode):
    result=catalog_review(folder)
    reset()
    panels = import_module("exercise-entries").audit(folder)
    old = read(HERE/"adapter-reload-entries.json")
    for kind in ("model","paper","lab","course"):
        increment=int(kind!="course")
        old_counts=old["categories"][kind]
        added=4 if kind=="lab" else increment
        assert panels["categories"][kind]==dict(old_counts,pages=old_counts["pages"]+increment,
                authored=old_counts["authored"]+3*added,questions=old_counts["questions"]+3*added,
                with_panels=old_counts["with_panels"]+added), panels["categories"]
    handled={"labs/video-generation","labs/unified-multimodal","labs/multimodal-evidence-assistant"}
    assert handled.issubset(old["without_panels"]["lab"])
    old["without_panels"]["lab"]=[p for p in old["without_panels"]["lab"] if p not in handled]
    assert panels["without_panels"]==old["without_panels"]
    assert panels["literal_backticks"]==[] and panels["media_only"]==old["media_only"]
    for key,data in [("sources",result),("entries",panels)]:
        path=HERE/(NAME+"-"+key+".json")
        if mode=="ordinary":
            write(path,data)
        else:
            assert read(path)==data
    return result


def ordinary():
    normal = ROOT/"docs/.vitepress/dist"
    sources(normal,"ordinary")
    paths = import_module("context-routes").check(normal)
    assert not paths["missing"]
    write(HERE/(NAME+"-routes.json"),paths)
    prod=import_module("production-links-20261209")
    links=prod.check()
    assert links["page_count"]==len(read(prod.CATALOG)) and not links["mismatches"] and not links["unresolved_body_targets"]
    links["build"]=read(HERE/(NAME+"-build.json"))["commit"]
    write(HERE/(NAME+"-links.json"),links)
    print(links["page_count"],links["body_local_links"],links["local_fragments"],paths["edges"])


def workbook(work, downloads):
    guard=import_module("factuality-units-bundle")
    assert downloads==["factuality-units.zip"]
    checks=guard.verify(work/"factuality-units.zip")
    assert checks==read(HERE/"factuality-units-guard.json")
    return checks


def positions(cli,port,mode):
    work=ROOT/"tmp"/(NAME+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    template=HERE/(NAME+"-positions.js")
    slugs=["models/gpt6-factuality","papers/gpt62-system-cards","labs/factuality-units",
           "labs/video-generation","labs/unified-multimodal","labs/multimodal-evidence-assistant"]
    config=dict(root=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn",slugs=slugs)
    script=work/template.name
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    result=import_module("kimi-sparse").exercise(cli,script)
    assert result["errors"]==[],result["errors"]
    cases=result["cases"]
    assert [(v["width"],v["slug"]) for v in cases]==[(w,s) for w in (360,1280) for s in slugs]
    assert all(v["removed"] and len(v["checks"])==2 for v in cases)
    if mode=="staged":
        previous=read(HERE/(NAME+"-ordinary-positions.json"))
        keys=("width","slug","ordinal","excerpt","heading")
        assert all(all(a[k]==b[k] for k in keys) for a,b in zip(previous["cases"],cases,strict=True))
    write(HERE/(NAME+"-"+mode+"-positions.json"),dict(result,script=digest(template)))
    print(mode,len(cases),max(c["delta"] for v in cases for c in v["checks"]),flush=True)


def browser(cli,port,mode):
    work=ROOT/"tmp"/(NAME+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix())
    template=HERE/(NAME+".js")
    script=work/template.name
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    ui=import_module("kimi-sparse").exercise(cli,script)
    ui["script"]=digest(template)
    assert len(ui["links"])==9 and len(ui["hits"])==18 and len(ui["questions"])==len(ui["layouts"])==54
    assert not ui["errors"] and len(set(ui["downloads"]))==1 and len(ui["states"])==9
    ui["checks"]=workbook(work,ui["downloads"])
    ui["screenshots"]={f"{i}-{w}":digest(work/f"{i}-{w}.png") for w in (320,390,1280) for i in range(3)}
    if mode=="staged":
        ordinary=read(HERE/(NAME+"-ordinary-browser.json"))
        assert all(v==ordinary[k] for k,v in ui.items() if k!="screenshots")
    write(HERE/(NAME+"-"+mode+"-browser.json"),ui)
    print(mode,len(ui["questions"]),len(ui["hits"]),ui["downloads"],flush=True)
    if mode=="staged":
        positions(cli,port,mode)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if sys.argv[1:] == ["ordinary"]:
        ordinary()
    elif sys.argv[1]=="browser":
        browser(sys.argv[2],4270,"ordinary")
    elif sys.argv[1]=="positions":
        positions(sys.argv[2],4270,"ordinary")
    elif sys.argv[1:]==["stage"]:
        stage.build()
    else:
        raise ValueError(sys.argv[1:])
