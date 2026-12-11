"""Check both rendered card exercises and the local-only staging run."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,read,write,digest

NAME = "view-controls"
base = import_module("answer-units")
stage = base.stage


def reset():
    stage.STEM = NAME
    stage.RECEIPT = HERE/(NAME+"-stage.json")


reset()


def sources(folder,mode):
    previous = HERE/"answer-units-sources.json"
    try:
        current = base.old.sources(folder,"staged")
        assert read(previous)==dict(current,previous_receipt=digest(HERE/"study-controls-sources.json"))
        result = dict(current,previous_receipt=digest(previous))
    finally:
        reset()
    panels = import_module("exercise-entries").audit(folder)
    old = read(HERE/"answer-units-entries.json")
    for kind,extra,slugs in [
        ("model",3,["models/molmo-grounding","models/smolvlm"]),
        ("paper",4,["papers/molmo-pixmo","papers/smolvlm"]),
        ("lab",5,["labs/card-points","labs/smolvlm-views"]),
        ("course",0,[])]:
        old_counts=old["categories"][kind]
        assert panels["categories"][kind]==dict(old_counts,authored=old_counts["authored"]+extra,
                questions=old_counts["questions"]+extra,with_panels=old_counts["with_panels"]+len(slugs))
        assert panels["without_panels"].get(kind,[])==[p for p in old["without_panels"][kind] if p not in slugs]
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


def workbook(work):
    with TemporaryDirectory() as temp:
        root,check=base.base.archive(work,Path(temp).resolve(),NAME)
        assert digest(work/"second.zip")==check["sha256"] and check["members"]==39
        def call(path):
            raw=subprocess.check_output([sys.executable,"-B","-X","utf8",path],cwd=root)
            return json.loads(raw)
        sweep=call("labs/194-card-points/move_point.py")
        cross=call("labs/195-smolvlm-views/compare_views.py")
        expected=read(HERE/(NAME+"-replay.json"))
        assert sweep["by_hit_count"]==expected["sweep"] and cross==expected["replay"]
        return dict(archive=check,counts=sweep["by_hit_count"],replay=cross)


def browser(cli,port,mode):
    work=ROOT/"tmp"/(NAME+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix())
    runner = import_module("kimi-sparse")
    def check(stem,config):
        template=HERE/(stem+".js")
        script=work/(stem+".js")
        script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),"utf8")
        result=runner.exercise(cli,script)
        result["script"]=digest(template)
        return result
    ui=check(NAME,config)
    assert len(ui["layouts"])==12*3*3 and len(ui["routes"])==4*3 and len(ui["returns"])==3
    assert ui["downloads"]==["labs/card-points","labs/smolvlm-views"]
    assert len(ui["columns"])==18 and sum(row[3] for row in ui["columns"])==72
    assert len(ui["counts"])==18 and not ui["errors"]
    assert all(abs(row["before"]-row["after"])<16 for row in ui["returns"])
    ui["replay"]=workbook(work)
    ui["screenshots"]={f"{item}-{w}":digest(work/f"{item}-{w}.png") for w in (320,390,1280) for item in ("points","panorama","points-end","panorama-end")}
    switches=check("chart-switches",dict(config,allPairs=True))
    old=read(HERE/"chart-switches-after.json")
    assert all(v==old[k] for k,v in switches.items())
    ui["switches"]=switches
    if mode=="staged":
        ordinary=read(HERE/(NAME+"-ordinary-browser.json"))
        assert all(v==ordinary[k] for k,v in ui.items() if k not in ("screenshots","returns"))
    write(HERE/(NAME+"-"+mode+"-browser.json"),ui)
    print(mode,ui["returns"],ui["replay"]["archive"],flush=True)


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
