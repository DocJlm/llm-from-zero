"""Verify adapter reload exercises, replay the browser download and check search, routes and pages."""
from importlib import import_module
import json
import sys
from hashlib import sha256
import subprocess

from part17_reader_zip import ROOT,HERE,read,write,digest

NAME = "adapter-reload"
base = import_module("answer-units")
stage = base.stage


def reset():
    stage.STEM = NAME
    stage.RECEIPT = HERE/(NAME+"-stage.json")


reset()


def catalog_review(folder):
    # Only two lab descriptions changed. Bind every other field to the preceding site.
    model=import_module("model-source-links")
    original=subprocess.check_output(["git","show","a3d5d5753:docs/.vitepress/theme/data/catalog.json"],cwd=ROOT)
    base=read(HERE/"project-walk-sources.json")
    assert sha256(original).hexdigest()==base["catalog"]
    old=json.loads(original)
    first,=[p for p in old if p["id"]=="lab-research-question"]
    second,=[p for p in old if p["id"]=="lab-evidence-reading"]
    assert first["hardware"]=="Python标准库和CPU即可；这是计数与研究设计练习，不运行模型"
    first["hardware"]="Python标准库和CPU即可；读者端计数与选题，附小层实测记录"
    entry,=[s for s in second["sources"] if s["title"]=="Microsoft loralib Linear"]
    assert entry["version"]=="固定commit的相关语句；不代表论文当年实现，不运行上游"
    entry["version"]="固定版本的相关语句。第 8 节另附有限 CPU 记录，与论文当年的实现分开"
    assert old==read(model.CATALOG)
    stamp=digest(model.CATALOG)
    proof=read(HERE/"m4-cache-source-links.json")
    records=list(proof["records"])
    for name in ("nemotron-width","history-state","claude-repairs"):
        raw=HERE/(name+"-new-sources.json")
        assert digest(raw)==read(HERE/(name+"-sources.json"))["responses_sha256"]
        records.extend(read(raw))
    assert len({r["url"] for r in records})==len(records)
    proof.update(records=records,urls=len(records),catalog_sha256=stamp)
    assert model.verify_rendered(folder,report=proof)==base["models"]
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
    assert len({p["url"] for p in papers["records"]})==len(papers["records"])==base["paper_urls"]
    papers.update(catalog_sha256=stamp,pages=base["papers"],urls=base["paper_urls"])
    rendered=import_module("paper-original-links").rendered(folder,papers)
    assert rendered["directory_cards"]==base["papers"] and rendered["article_links"]==base["links"]
    return dict(base,catalog=stamp,previous_receipt=digest(HERE/"project-walk-sources.json"),
                revised_lab_fields=["lab-research-question.hardware","lab-evidence-reading.Microsoft loralib Linear.version"])


def sources(folder,mode):
    result=catalog_review(folder)
    reset()
    panels = import_module("exercise-entries").audit(folder)
    old = read(HERE/"project-walk-entries.json")
    for kind,extra,slugs in [
        ("model",0,[]),("paper",0,[]),("course",0,[]),
        ("lab",9,["labs/research-question","labs/evidence-reading","labs/replication-target"])]:
        old_counts=old["categories"][kind]
        assert panels["categories"][kind]==dict(old_counts,authored=old_counts["authored"]+extra,
                questions=old_counts["questions"]+extra,with_panels=old_counts["with_panels"]+len(slugs))
        assert panels["without_panels"].get(kind,[])==[p for p in old["without_panels"].get(kind,[]) if p not in slugs]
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
    guard=import_module("adapter-reload-bundle")
    materials=read(HERE/"lab-deliverables.json")["materials"]
    archives={path:d for k in ["research-question","evidence-reading","replication-target"] for path,d in materials[k]["packages"].items()}
    assert {s.split("/")[-1] for s in archives}|{"adapter-reload.zip"}==set(downloads)
    for path, item in archives.items():
        assert digest(work/path.split("/")[-1])==item["sha256"]
    checks=guard.verify(work/"adapter-reload.zip")
    assert checks==read(HERE/"adapter-reload-guard.json")
    return checks


def browser(cli,port,mode):
    work=ROOT/"tmp"/(NAME+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix())
    template=HERE/(NAME+".js")
    script=work/template.name
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    ui=import_module("kimi-sparse").exercise(cli,script)
    ui["script"]=digest(template)
    assert len(ui["links"])==len(ui["hits"])==9 and len(ui["questions"])==len(ui["layouts"])==27
    assert not ui["errors"] and len(set(ui["downloads"]))==6 and len(ui["states"])==9
    ui["checks"]=workbook(work,ui["downloads"])
    ui["screenshots"]={f"{i}-{w}":digest(work/f"{i}-{w}.png") for w in (320,390,1280) for i in range(3)}
    if mode=="staged":
        ordinary=read(HERE/(NAME+"-ordinary-browser.json"))
        assert all(v==ordinary[k] for k,v in ui.items() if k!="screenshots")
    write(HERE/(NAME+"-"+mode+"-browser.json"),ui)
    print(mode,len(ui["questions"]),len(ui["hits"]),ui["downloads"],flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if sys.argv[1:] == ["ordinary"]:
        ordinary()
    elif sys.argv[1]=="browser":
        browser(sys.argv[2],4270,"ordinary")
    elif sys.argv[1:]==["stage"]:
        stage.build()
    else:
        raise ValueError(sys.argv[1:])
