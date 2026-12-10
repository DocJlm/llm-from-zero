"""Verify scores and links in both local layouts; replay from the actual browser downloads."""
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,digest,read,write

STEM="tulu-reader"
stage=import_module("joint-evidence-stage")
stage.STEM=STEM
stage.RECEIPT=HERE/(STEM+"-stage.json")
prod=import_module("production-links-20261209")
media=import_module("shelf-edition-assets")


def bind_normal():
    head=stage.git("rev-parse","HEAD")
    stage.base.confirm(head,head)
    assert not stage.git("status","--porcelain","--","labs")
    task=ROOT/"tmp/tulu-production-test.log"
    values={k:int(v) for k,v in re.findall(r"^# (tests|pass|fail|skipped|todo|cancelled) (\d+)\r?$",
            task.read_text(encoding="utf-8-sig"),re.M)}
    assert values["pass"]==values["tests"]==618 and sum(values.values())==1236
    log=ROOT/"tmp/tulu-production-build.log"
    s=log.read_text(encoding="utf-8-sig")
    write(HERE/(STEM+"-test.json"),dict(commit=head,exit=0,sha256=digest(task),**values))
    write(HERE/(STEM+"-build.json"),dict(commit=head,exit=0,sha256=digest(log),
          seconds=float(re.search(r"build complete in ([\d.]+)s",s)[1]),chunk_warning="larger than 500" in s,
          docs=stage.git("rev-parse",head+":docs"),labs=stage.git("rev-parse",head+":labs")))


def replay(file,code,cpu):
    rows=read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")["files"]
    single,=[r for r in rows if r["path"]=="labs/finetuning-experiments/finetuning-experiments.zip"]
    assert digest(file)==single["sha256"]
    with TemporaryDirectory() as dest:
        with ZipFile(file) as zipped:
            assert zipped.testzip() is None and all(n.startswith("finetuning-experiments/") and ".." not in Path(n).parts
                                                    for n in zipped.namelist())
            zipped.extractall(dest)
        book=Path(dest)/"finetuning-experiments"
        command=[sys.executable,"-B","-I","-S","-X","utf8","-"]
        lines=subprocess.check_output(command,input=code.encode("utf8"),cwd=book).decode("utf8").splitlines()
        assert lines==["-0.045213 0.697207","-0.008790 0.694052","-0.087897 0.704210"]
        new=json.loads(subprocess.check_output([str(cpu),"-B","-X","utf8",str(HERE/"tulu-pairs.py"),str(book)],cwd=dest))
        assert new==read(HERE/"tulu-pairs.json")
    return dict(zip_sha256=single["sha256"],rendered_output=lines,code_sha256=sha256(code.encode()).hexdigest(),
                checkpoints_replayed=1,parameter_comparisons=sum(r["parameters"] for r in new["rows"]),
                max_gradient_error=max(r["max_gradient_error"] for r in new["rows"]))


def browser(folder,cli,cpu):
    work=ROOT/"tmp"/("tulu-stage-reader" if folder else "tulu-normal-reader")
    work.mkdir(exist_ok=True)
    release=None
    if folder:
        item,=[r for r in read(folder/"manifest.json")["release"] if r["path"].endswith("/finetuning-experiments.zip")]
        release=dict(url=item["url"],path=(folder/"release"/item["name"]).as_posix())
    port=4268 if folder else 4270
    config=dict(work=work.as_posix(),base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",release=release)
    template=HERE/(STEM+".js")
    run=work/"run.js"
    run.write_text(template.read_text(encoding="utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    ui=import_module("kimi-sparse").exercise(cli,run)
    code=ui.pop("code")
    assert ui["checked"]==[320,390,1280] and not ui["errors"]
    return dict(interactions=ui,download=replay(work/"finetuning-experiments.zip",code,cpu),
                screenshots={str(w):digest(work/f"answers-{w}.png") for w in ui["checked"]})


def verify(cli,cpu,folder=None):
    facts=stage.verify(folder) if folder else read(HERE/(STEM+"-build.json"))
    if folder:
        assert stage.git("rev-parse",facts["commit"]+":labs")==read(HERE/(STEM+"-build.json"))["labs"]
    normal=prod.DIST
    prod.DIST=folder/"pages" if folder else normal
    check=prod.check()
    assert check["page_count"]==530 and not check["mismatches"] and not check["unresolved_body_targets"]
    catalog=read(prod.CATALOG)
    assets=media.audit(prod.DIST,catalog)
    if folder:
        assert assets==media.audit(normal,catalog)
    assets.pop("pages")
    search=read(HERE/(STEM+"-index.json"))
    archive=read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")
    assert archive["archives"]==157 and not archive["missing"]
    ui=browser(folder,cli,cpu)
    report=dict(commit=facts["commit"],pages=check["page_count"],kinds=check["kinds"],body=check["body_local_links"],
                fragments=check["local_fragments"],assets=assets,queries=search["priorChecks"]+len(search["hits"]),
                archive_count=archive["archives"],script=digest(HERE/(STEM+".js")),ui=ui)
    if folder:
        files=import_module("pages-rehearsal").compare_downloads(folder,read(HERE/(STEM+"-build.json")),facts)
        assert files["checked_zip_targets"]==157
        subprocess.run(["node","--max-old-space-size=6144",str(HERE/"search-parts-pages.mjs"),str(folder),STEM],
                       cwd=ROOT,check=True,timeout=600)
        index=read(HERE/(STEM+"-pages.json"))
        assert index["probes"]==report["queries"] and not index["changedTop16"]
        pagers=import_module("course-pagers").verify(cli,folder,STEM)
        write(HERE/(STEM+"-pagers.json"),pagers)
        report.update(files=files,uploaded=read(folder/"manifest.json")["uploaded"],
                      navigation={k:pagers[k] for k in ("forward","backward","part_boundaries")})
    write(HERE/(STEM+("-staged.json" if folder else "-ordinary.json")),report)
    print(report["pages"],report["queries"],report["body"],report["fragments"],ui["download"],flush=True)


def preview(folder,cli,cpu):
    work=ROOT/"tmp/tulu-stage-reader";work.mkdir(exist_ok=True)
    with (work/"preview.log").open("wb") as log:
        proc=subprocess.Popen(["node",str(ROOT/"node_modules/vite/bin/vite.js"),"preview","--config","preview.config.mjs",
             "--host","127.0.0.1","--port","4268","--strictPort","--outDir",str(folder/"pages")],cwd=ROOT,
             stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
        try:
            url="http://127.0.0.1:4268/llm-from-zero/zh-cn/papers/tulu-3"
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError("Staged preview exited")
                try:
                    with urlopen(url,timeout=2) as r:
                        assert sha256(r.read()).hexdigest()==digest(folder/"pages/zh-cn/papers/tulu-3.html")
                    break
                except URLError:
                    time.sleep(.2)
            else:
                raise TimeoutError("Staged preview did not start")
            verify(cli,cpu,folder)
        finally:
            proc.terminate()
            proc.wait(timeout=30)


if __name__=="__main__":
    assert __debug__
    action=sys.argv[1]
    if action=="stage":
        stage.build()
    elif action=="bind":
        bind_normal()
    elif action=="normal":
        verify(sys.argv[2],Path(sys.argv[3]).resolve(strict=True))
    elif action=="preview":
        preview(Path(sys.argv[4]).resolve(strict=True),sys.argv[2],Path(sys.argv[3]).resolve(strict=True))
    else:
        raise ValueError(action)
