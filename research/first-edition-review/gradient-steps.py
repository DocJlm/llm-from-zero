"""Check the gradient controls and the local-only staging run."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,read,write,digest

NAME = "gradient-steps"
base = import_module("answer-units")
stage = base.stage


def reset():
    stage.STEM = NAME
    stage.RECEIPT = HERE/(NAME+"-stage.json")


reset()


def sources(folder,mode):
    previous = HERE/"view-controls-sources.json"
    try:
        current = base.old.sources(folder,"staged")
        assert read(previous)==dict(current,previous_receipt=digest(HERE/"answer-units-sources.json"))
        result = dict(current,previous_receipt=digest(previous))
    finally:
        reset()
    panels = import_module("exercise-entries").audit(folder)
    old = read(HERE/"view-controls-entries.json")
    for kind,extra,slugs in [
        ("model",0,[]),("paper",4,["papers/ultrascale-pipeline"]),
        ("lab",4,["labs/microbatch-reduction"]),("course",5,[])]:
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
        assert digest(work/"second.zip")==check["sha256"] and check["members"]==13
        def call(*args):
            raw=subprocess.check_output([sys.executable,"-B","-I","-S","-X","utf8",
                                         "labs/193-microbatch-reduction/step_math.py",*args],cwd=root)
            return json.loads(raw)
        sweep=call("01011101","--sweep")
        sgd=call("--trace","sgd")
        adam=call("--trace","adamw","--check","research/reading/microbatch-steps-20261211/updates.json")
        expected=read(HERE/(NAME+"-replay.json"))
        assert sweep["summary"]==expected["sweep"] and adam["replay"]==expected["replay"]
        assert sgd["two_steps"]!=adam["two_steps"]
        return dict(archive=check,summary=sweep["summary"],replay=adam["replay"],
                    sgd=sgd["two_steps"],adamw=adam["two_steps"])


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
    config["rows"]=import_module("gradient-steps-math").expected()
    ui=check(NAME,config)
    assert len(ui["layouts"])==9 and len(ui["routes"])==6*3 and len(ui["returns"])==3
    assert ui["downloads"]==["labs/microbatch-reduction","papers/ultrascale-pipeline"]
    assert ui["sweep"]==dict(cases=256,components=6120,weights=6120,losses=1020)
    assert len(ui["questions"])==13*3 and not ui["errors"]
    assert all(abs(row["before"]-row["after"])<16 for row in ui["returns"])
    ui["replay"]=workbook(work)
    ui["screenshots"]={f"{item}-{w}":digest(work/f"{item}-{w}.png") for w in (320,390,1280) for item in ("base","cross","empty","adam")}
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
