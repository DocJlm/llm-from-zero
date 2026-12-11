"""Check GLM classroom cases and the local-only staging run."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,read,write,digest

NAME = "glm-windows"
base = import_module("answer-units")
stage = base.stage


def reset():
    stage.STEM = NAME
    stage.RECEIPT = HERE/(NAME+"-stage.json")


reset()


def sources(folder,mode):
    previous = HERE/"rank-shares-sources.json"
    try:
        current = base.old.sources(folder,"staged")
        assert read(previous)==dict(current,previous_receipt=digest(HERE/"gradient-steps-sources.json"))
        result = dict(current,previous_receipt=digest(previous))
    finally:
        reset()
    panels = import_module("exercise-entries").audit(folder)
    old = read(HERE/"rank-shares-entries.json")
    for kind,extra,slugs in [
        ("model",0,[]),("paper",0,[]),("course",0,[]),
        ("lab",12,["labs/glm-blank-infilling","labs/glm130b-gradient-shrink","labs/chatglm-context-budget"])]:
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


def workbook(work):
    expected=read(HERE/(NAME+"-bundle.json"))
    for link in ("leak","step","cache"):
        assert digest(work/(link+".zip"))==expected["sha256"]
    with TemporaryDirectory() as tmp:
        root=import_module("glm-windows-replay").check_zip(Path(tmp),work/"leak.zip")
        reader="labs/126-glm-blank-infilling/short_cpu/read_runs.py"
        cli=[sys.executable,"-B","-I","-S","-X","utf8",reader]
        reports=[]
        for seed,i in [(17,1),(29,8),(43,4)]:
            args=cli+["--seed",str(seed),"--window",str(i)]
            got=subprocess.check_output(args,cwd=root)
            assert got==subprocess.check_output(args,cwd=ROOT)
            reports.append([seed,i,got.decode("utf8").splitlines()])
    return dict(archive=expected["sha256"],members=len(expected["members"]),reports=reports)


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
    folder=ROOT/"docs/.vitepress/theme/data"
    config["data"]=read(folder/"glm-windows.json")
    assert digest(folder/"glm-windows.json")==read(HERE/(NAME+"-data.json"))["view"]
    ui=check(NAME,config)
    assert len(ui["layouts"])==27 and len(ui["routes"])==5*3 and len(ui["returns"])==3
    assert ui["downloads"]==["leak","step","cache"]
    assert [r["checks"] for r in ui["runs"]]==[6,96,12]*3
    assert len(ui["questions"])==12*3 and not ui["errors"]
    assert all(abs(row["before"]-row["after"])<16 for row in ui["returns"])
    ui["replay"]=workbook(work)
    ui["screenshots"]={f"{item}-{w}":digest(work/f"{item}-{w}.png") for w in (320,390,1280) for item in ("leak","step","cache","gradient")}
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
