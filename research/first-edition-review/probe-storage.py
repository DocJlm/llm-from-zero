"""Review the rendered lessons, run the browser downloads, and relate the new paper card to frozen source records."""
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import requests
from part17_reader_zip import ROOT,HERE,digest,read,write

STEM="probe-storage"
previous=import_module("smol-views")
stage=previous.stage
stage.STEM=STEM
stage.RECEIPT=HERE/(STEM+"-stage.json")
PRIOR="1e9132f90e11b1ef351241044caf708dbf71d27b"
RUNTIME=ROOT/".references/lab-source-replay-20261211/runtime"
PROBE="research/reading/probe-controls-20261211.py"
MEMORY="labs/72-data-parallel-training/memory_probe.py"


def sources(folder,mode):
    family=import_module("model-source-links")
    papers=import_module("paper-original-links")
    prior=subprocess.check_output(["git","show",PRIOR+":docs/.vitepress/theme/data/catalog.json"],cwd=ROOT)
    models=family.verify_rendered(folder,"m4-cache-source-links.json",source_catalog=prior)
    old=read(HERE/"paper-original-links-20261211.json")
    assert old["catalog_sha256"]==sha256(prior).hexdigest()
    old_papers={p["slug"]:p for p in json.loads(prior) if p["kind"]=="paper"}
    current={p["slug"]:p for p in read(family.CATALOG) if p["kind"]=="paper"}
    addition="papers/probe-controls"
    assert set(current)==set(old_papers)|{addition} and addition not in old_papers
    assert all(current[k]==row for k,row in old_papers.items())
    paper=current[addition]
    file=HERE/(STEM+"-new-original.json")
    if mode=="ordinary":
        cache=ROOT/".references/probe-storage-sources-20261211"
        cache.mkdir(parents=True,exist_ok=True)
        with requests.Session() as client:
            row=family.probe(client,paper["originalUrl"],cache)
            if row["outcome"]=="html_prefix_without_title":
                row["title_check"]=family.probe(client,paper["originalUrl"],cache,limit=393216,tag="-title")
        title=row.get("title") or row.get("title_check",{}).get("title") or ""
        assert row["status"]==200 and paper["originalTitle"].lower() in title.lower()
        write(file,row)
    row=read(file)
    assert row["url"]==paper["originalUrl"] and all(r["url"]!=row["url"] for r in old["records"])
    added=dict(**row,papers=[dict(slug=addition,link=paper["originalUrl"],title=paper["originalTitle"])])
    combined=dict(**old)
    combined.update(catalog_sha256=digest(family.CATALOG),pages=len(current),urls=old["urls"]+1,records=[*old["records"],added])
    rendered=papers.rendered(folder,combined)
    result=dict(model_sources=models,paper_cards=rendered["directory_cards"],article_links=rendered["article_links"],
                paper_urls=combined["urls"],inherited_paper_urls=old["urls"],new_public_response=digest(file),
                inherited_paper_report=digest(HERE/"paper-original-links-20261211.json"),
                inherited_model_report=digest(HERE/"m4-cache-source-links.json"),prior_commit=PRIOR)
    if mode=="ordinary":
        write(HERE/(STEM+"-sources.json"),result)
    else:
        assert result==read(HERE/(STEM+"-sources.json"))
    return result


def unpack(work,dest,name,bundle):
    archive=work/(name+".zip")
    expected=read(HERE/(bundle+"-bundle.json"))
    assert digest(archive)==expected["sha256"] and archive.stat().st_size==expected["bytes"]
    members={name+"/"+k:h for k,h in expected["members"].items()}
    with ZipFile(archive) as z:
        assert set(z.namelist())==set(members) and len(z.namelist())==len(members) and z.testzip() is None
        for n,h in members.items():
            assert (dest/n).resolve().is_relative_to(dest) and sha256(z.read(n)).hexdigest()==h
        z.extractall(dest)
    return dest/name,dict(sha256=expected["sha256"],bytes=expected["bytes"],members=len(members))


def replay(work,commands):
    python={k:Path(os.environ.get(var,RUNTIME/default/"Scripts/python.exe")).resolve(strict=True) for k,var,default in [
        ("cpu","BOOK_REVIEW_CPU_PYTHON","cpu"),("gloo","BOOK_REVIEW_GLOO_PYTHON","gloo271"),("cuda","BOOK_REVIEW_GPU_PYTHON","cuda271")]}
    def run(kind,args,folder):
        print("Replaying",kind,folder.name,*args,flush=True)
        subprocess.run([python[kind],*args],cwd=folder,check=True)
    with TemporaryDirectory() as tmp:
        dest=Path(tmp).resolve()
        probe,probe_zip=unpack(work,dest,"probe-controls","probe-controls")
        run("cpu",["-B","-X","utf8",PROBE,"--fetch","--report","fresh.json"],probe)
        assert (probe/"fresh.json").read_bytes()==(probe/PROBE).with_suffix(".json").read_bytes()
        probe_zip.update(recomputed=digest(probe/"fresh.json"),fresh_inputs=sum(f.is_file() for f in (probe/".references").rglob("*")))
        assert probe_zip["fresh_inputs"]==4
        memory,memory_zip=unpack(work,dest,"update-memory","update-memory")
        validate=import_module("update-memory-evidence").validate
        rows=[]
        for opt,line in zip(("sgd","adamw"),commands.strip().splitlines(),strict=True):
            args=shlex.split(line)
            assert args==["python","-B","-X","utf8",MEMORY,"--optimizer",opt,"--output",opt+".json"]
            run("gloo",args[1:],memory)
            data=read(memory/(opt+".json"))
            validate(data)
            rows.append(data)
        for kind,device,count,case in [("gloo","cpu",2,"B"),("cuda","cuda",1,"A")]:
            name=device+"-"+str(count)+".json"
            run(kind,["-B","-X","utf8",MEMORY,"--device",device,"--ranks",str(count),"--optimizer","adamw","--case",case,"--output",name],memory)
            data=read(memory/name)
            validate(data)
            rows.append(data)
        frozen=read(HERE/"update-memory-measured.json")["runs"]
        for data in rows:
            old,=[r for r in frozen if all(r[k]==data[k] for k in ("optimizer","case","device","world_size","torch"))]
            for a,b in zip(data["ranks"],old["ranks"],strict=True):
                for field in ("updated","gradients"):
                    assert max(abs(x-y) for x,y in zip(a[field],b[field],strict=True))<1e-12
        memory_zip["runs"]=[dict(device=r["device"],ranks=r["world_size"],case=r["case"],optimizer=r["optimizer"],
                             end=[s["stages"][-1] for s in r["ranks"]],update_error=max(s["max_update_error"] for s in r["ranks"])) for r in rows]
        return dict(probe=probe_zip,memory=memory_zip)


def browser(cli,port,mode):
    work=ROOT/"tmp"/(STEM+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    template=HERE/(STEM+"-reader.js")
    script=work/"reader.js"
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix())
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    result=import_module("kimi-sparse").exercise(cli,script)
    code=result.pop("code")
    out=subprocess.check_output([sys.executable,"-B","-I","-S","-X","utf8","-"],input=code.encode()).decode().strip()
    assert out=="25147 84.04 93.0 -8.96" and not result["errors"]
    result.update(script=digest(template),rendered_output=out,code_sha256=sha256(code.encode()).hexdigest(),
                  downloads=replay(work,result.pop("commands")),screenshots={str(r["width"]):digest(work/f"table-{r['width']}.png") for r in result["widths"]})
    write(HERE/(STEM+"-"+mode+"-browser.json"),result)
    print(out,result["widths"],flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    action=sys.argv[1]
    if action=="bind":
        previous.bind(STEM,STEM)
    elif action=="stage":
        stage.build()
    elif action=="browser":
        browser(sys.argv[2],int(sys.argv[3]),sys.argv[4])
    elif action=="sources":
        print(sources(Path(sys.argv[2]),sys.argv[3]))
    else:
        raise ValueError(action)
