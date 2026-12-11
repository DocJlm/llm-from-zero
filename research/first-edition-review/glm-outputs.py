"""Check five GLM extensions and revised programs and the local-only staging run."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,read,write,digest

NAME = "glm-outputs"
base = import_module("answer-units")
stage = base.stage


def reset():
    stage.STEM = NAME
    stage.RECEIPT = HERE/(NAME+"-stage.json")


reset()


def sources(folder,mode):
    previous = HERE/"glm-windows-sources.json"
    try:
        current = base.old.sources(folder,"staged")
        assert read(previous)==dict(current,previous_receipt=digest(HERE/"rank-shares-sources.json"))
        result = dict(current,previous_receipt=digest(previous))
    finally:
        reset()
    panels = import_module("exercise-entries").audit(folder)
    old = read(HERE/"glm-windows-entries.json")
    for kind,extra,slugs in [
        ("model",0,[]),("paper",0,[]),("course",0,[]),
        ("lab",14,["labs/glmv-curriculum-sampling","labs/glm5-async-credit","labs/bebop-rejection","labs/sao-credit","labs/mhc-mixing"])]:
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


def workbook(work, port):
    from urllib.request import urlopen
    from zipfile import ZipFile
    guard=import_module("glm-outputs-guard")
    old=read(HERE/"glm-five-downloads.json")["runs"]
    manifests=read(HERE/"glm-outputs-bundle.json")
    checks=read(HERE/"glm-outputs-guard.json")
    assert checks["checker"]==digest(HERE/"glm-outputs-guard.py")
    report={}
    for slug,base_case in old.items():
        prior=work/(slug+"-v1.zip")
        assert digest(prior)==base_case["archive"]
        lab,=[p for p in ROOT.glob("labs/*-"+slug) if p.is_dir()]
        name=lab.relative_to(ROOT).as_posix()
        if name not in manifests:
            with TemporaryDirectory() as tmp:
                with ZipFile(prior) as z:
                    assert z.testzip() is None
                    z.extractall(tmp)
                script,=Path(tmp).glob("lab*/run.py")
                assert digest(script)==digest(lab/"run.py")
                out=script.parent/"new"
                cli=[str(guard.PY),"-B","-X","utf8",script.name,"--out",out.name]
                subprocess.run(cli,cwd=script.parent,capture_output=True,check=True)
                result=digest(out/"results.json")
                assert result==base_case["original"]
                for flags in ([],["-O"]):
                    retry=cli[:1]+flags+cli[1:]
                    assert subprocess.run(retry,cwd=script.parent,capture_output=True).returncode!=0
                    assert digest(out/"results.json")==result
                report[name]=dict(old=digest(prior),result=result)
            continue
        new=work/(slug+"-v2.zip")
        meta=manifests[name]
        assert digest(new)==meta["sha256"] and meta["source"]==digest(prior)
        prefix=f"http://127.0.0.1:{port}/llm-from-zero/{name}/"
        with urlopen(prefix+"SHA256SUMS.txt",timeout=20) as r:
            sums=r.read()
        from hashlib import sha256
        assert sha256(sums).hexdigest()==meta["hashes"]
        hashes={n:h for h,n in (line.split() for line in sums.decode().splitlines())}
        assert hashes[new.name]==meta["sha256"] and hashes[prior.name]==meta["source"]
        with urlopen(prefix+"run-v2.py.txt",timeout=20) as r:
            assert sha256(r.read()).hexdigest()==meta["program"]==hashes["run-v2.py.txt"]
        with TemporaryDirectory() as tmp:
            dest=Path(tmp).resolve()
            with ZipFile(new) as z:
                assert z.testzip() is None and len(z.namelist())==meta["members"]
                manifest=json.loads(z.read("MANIFEST.json"))
                assert sorted(item["path"] for item in manifest["files"])==sorted(set(z.namelist())-{"MANIFEST.json"})
                for item in manifest["files"]:
                    raw=z.read(item["path"])
                    assert len(raw)==item["bytes"] and sha256(raw).hexdigest()==item["sha256"]
                assert all(dest in (dest/k).resolve().parents for k in z.namelist())
                z.extractall(dest)
            page="docs/zh-cn/labs/"+slug+".md"
            assert digest(dest/page)==digest(ROOT/page)
            assert digest(dest/name/"run.py")==meta["program"]
            results=guard.run(dest,name,dest)
            assert results==checks["checks"][name] and results["preserved_report"]==base_case["original"]
            report[name]=dict(old=digest(prior),new=digest(new),checks=results)
    return report


def browser(cli,port,mode):
    work=ROOT/"tmp"/(NAME+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix())
    template=HERE/(NAME+".js")
    script=work/template.name
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    ui=import_module("kimi-sparse").exercise(cli,script)
    ui["script"]=digest(template)
    assert len(ui["links"])==len(ui["hits"])==15 and len(ui["questions"])==len(ui["layouts"])==42
    assert not ui["errors"] and len(set(ui["downloads"]))==8
    ui["checks"]=workbook(work,port)
    ui["screenshots"]={f"{i}-{w}":digest(work/f"{i}-{w}.png") for w in (320,390,1280) for i in range(5)}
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
