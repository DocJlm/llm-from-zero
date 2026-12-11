"""Check two DDP replicas and word-form scoring and the local-only staging run."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,read,write,digest

NAME = "rank-shares"
base = import_module("answer-units")
stage = base.stage


def reset():
    stage.STEM = NAME
    stage.RECEIPT = HERE/(NAME+"-stage.json")


reset()


def sources(folder,mode):
    previous = HERE/"gradient-steps-sources.json"
    try:
        current = base.old.sources(folder,"staged")
        assert read(previous)==dict(current,previous_receipt=digest(HERE/"view-controls-sources.json"))
        result = dict(current,previous_receipt=digest(previous))
    finally:
        reset()
    panels = import_module("exercise-entries").audit(folder)
    old = read(HERE/"gradient-steps-entries.json")
    for kind,extra,slugs in [
        ("model",5,["models/tulu-post-training","models/minimax-m4"]),
        ("paper",6,["papers/probe-controls"]),("lab",5,["labs/glm45-reward-gradients"]),("course",4,[])]:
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
    with TemporaryDirectory() as tmp:
        root,meta=base.base.archive(work,Path(tmp).resolve(),NAME)
        assert digest(work/"second.zip")==meta["sha256"] and meta["members"]==11
        out=json.loads(subprocess.check_output([sys.executable,"-B","-I","-S","-X","utf8",
                  "labs/193-microbatch-reduction/rank_shares.py","11110000","--check"],cwd=root))
        assert out["verify"]==read(HERE/"rank-shares-replay.json")["verify"]
        halves=[v["first"] for v in out["rules"].values()]
        assert halves[0]==halves[1]==2*halves[2]
        other,info=base.base.archive(work,Path(tmp).resolve(),"probe-types")
        assert info["members"]==8
        expected=read(HERE/"probe-types-replay.json")
        for name,row in expected["received"].items():
            relative=Path(".references/hewitt-control-20261211")/("files/control-tasks" if name=="task.py" else "data")/name
            assert row["sha256"]==digest(ROOT/relative)
            (other/relative).parent.mkdir(parents=True,exist_ok=True)
            (other/relative).write_bytes((ROOT/relative).read_bytes())
        cpu=ROOT/".references/lab-source-replay-20261211/runtime/cpu/Scripts/python.exe"
        subprocess.run([cpu,"-B","-X","utf8","research/reading/probe-types-20261211.py","--out","fresh.json"],
                       check=True,stdout=subprocess.PIPE,cwd=other)
        assert digest(other/"fresh.json")==expected["two_replays"]
        return dict(archive=meta,second=info,ddp=out["verify"],probe=expected["two_replays"])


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
    config["rank"]=read(folder/"rank-shares.json")
    config["probe"]=read(folder/"probe-types.json")
    config["glm"]=read(ROOT/"research/reading/three-exercises-20261211.json")["glm"]["examples"]
    plan=read(HERE/"rank-shares-data.json")
    assert all(digest(folder/k)==v for k,v in plan["views"].items())
    ui=check(NAME,config)
    assert len(ui["layouts"])==18 and len(ui["routes"])==8*3 and len(ui["returns"])==3
    assert ui["downloads"]==["rank-shares","second","probe-types"]
    assert ui["rank"]==[21]*3 and ui["probe"]==[20]*3 and ui["signs"]==[5]*3
    assert len(ui["questions"])==20*3 and not ui["errors"]
    assert all(abs(row["before"]-row["after"])<16 for row in ui["returns"])
    ui["replay"]=workbook(work)
    ui["screenshots"]={f"{item}-{w}":digest(work/f"{item}-{w}.png") for w in (320,390,1280) for item in ("empty","thirds","all","multiple")}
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
