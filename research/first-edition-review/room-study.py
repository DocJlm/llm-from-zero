"""Verify room study exercises, replay the browser download and check search, routes and pages."""
from importlib import import_module
import json
import sys

from part17_reader_zip import ROOT,HERE,read,write,digest

NAME = "room-study"
base = import_module("answer-units")
stage = base.stage


def reset():
    stage.STEM = NAME
    stage.RECEIPT = HERE/(NAME+"-stage.json")


reset()


def sources(folder,mode):
    previous = HERE/"glm-outputs-sources.json"
    try:
        current = base.old.sources(folder,"staged")
        assert read(previous)==dict(current,previous_receipt=digest(HERE/"glm-windows-sources.json"))
        result = dict(current,previous_receipt=digest(previous))
    finally:
        reset()
    panels = import_module("exercise-entries").audit(folder)
    old = read(HERE/"glm-outputs-entries.json")
    for kind,extra,slugs in [
        ("model",0,[]),("paper",0,[]),("course",0,[]),
        ("lab",9,["labs/controlled-comparisons","labs/failure-evidence","labs/research-records"])]:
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
    guard=import_module("room-study-guard")
    archives=read(HERE/"room-study-originals.json")["packages"]
    assert {s.split("/")[-1] for s in archives}|{"room-study.zip"}==set(downloads)
    for path, item in archives.items():
        assert digest(work/path.split("/")[-1])==item["sha256"]
    checks=guard.check(work/"room-study.zip")
    assert checks==read(HERE/"room-study-guard.json")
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
    assert not ui["errors"] and len(set(ui["downloads"]))==7 and len(ui["states"])==9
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
