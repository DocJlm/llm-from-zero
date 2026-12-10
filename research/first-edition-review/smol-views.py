"""Check the rendered experiment and rerun the frozen model from the actual browser download."""
import argparse
from ast import literal_eval
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

STEM = "smol-views"
stage = import_module("joint-evidence-stage")
stage.STEM = STEM
stage.RECEIPT = HERE / (STEM + "-stage.json")
prod = import_module("production-links-20261209")
lab = ROOT / "labs/195-smolvlm-views"
reading = ROOT / "research/reading"
cpu = ROOT / ".venv-dense/Scripts/python.exe"


def bind(stem=STEM, log_prefix="smol"):
    head = stage.git("rev-parse", "HEAD")
    stage.base.confirm(head, head)
    assert not stage.git("status", "--porcelain", "--", "labs")
    tests = ROOT / f"tmp/{log_prefix}-production-test.log"
    counts = {k:int(v) for k,v in re.findall(r"^# (tests|pass|fail|skipped|todo|cancelled) (\d+)\r?$",
              tests.read_text(encoding="utf-8-sig"), re.M)}
    assert counts == {"tests":618, "pass":618, "fail":0, "skipped":0, "todo":0, "cancelled":0}
    log = ROOT / f"tmp/{log_prefix}-production-build.log"
    content = log.read_text(encoding="utf-8-sig")
    write(HERE / (stem+"-test.json"), dict(commit=head, exit=0, sha256=digest(tests), **counts))
    write(HERE / (stem+"-build.json"), dict(commit=head, exit=0, sha256=digest(log),
          seconds=float(re.search(r"build complete in ([\d.]+)s",content)[1]), chunk_warning="larger than 500" in content,
          docs=stage.git("rev-parse",head+":docs"), labs=stage.git("rev-parse",head+":labs")))


def browser(cli, folder):
    port = 4268 if folder else 4270
    work = ROOT / "tmp" / ("smol-staged-browser" if folder else "smol-ordinary-browser")
    work.mkdir(exist_ok=True)
    rows = read(reading/"smolvlm-cards-20261210.json")["rows"]
    config = dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/", work=work.as_posix(), rows=rows,
                  pixels=read(lab/"pixels.json"))
    template = HERE / "smol-views-reader.js"
    run = work/"run.js"
    run.write_text(template.read_text(encoding="utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    ui = import_module("kimi-sparse").exercise(cli,run)
    assert not ui["errors"] and [r["width"] for r in ui["checks"]] == [320,390,1280]
    code = ui.pop("code")
    out = subprocess.check_output([sys.executable,"-B","-I","-S","-X","utf8","-"],input=code.encode())
    assert literal_eval(out.decode()) == [[0,1,4,5],[2,3,6,7],[8,9,12,13],[10,11,14,15]]
    return dict(**ui, rendered_blocks=literal_eval(out.decode()), code_sha256=sha256(code.encode()).hexdigest(),
                script_sha256=digest(template),download=replay(work/"smolvlm-views.zip",not folder),
                screenshots={str(r["width"]):digest(work/("views-%s.png"%r["width"])) for r in ui["checks"]})


def replay(file, regenerate):
    bundle = read(HERE/"smol-views-bundle.json")
    assert digest(file) == bundle["sha256"]
    with TemporaryDirectory() as dest:
        root = Path(dest)
        with ZipFile(file) as archive:
            expected = {"smolvlm-views/"+n:h for n,h in bundle["members"].items()}
            assert len(expected)==len(archive.namelist())==33 and set(expected)==set(archive.namelist())
            assert archive.testzip() is None
            assert all(sha256(archive.read(n)).hexdigest()==h for n,h in expected.items())
            archive.extractall(root)
        book = root/"smolvlm-views"
        check = [str(cpu),"-B","-X","utf8",str(book/"labs/195-smolvlm-views/inspect_views.py")]
        checked = json.loads(subprocess.check_output(check,cwd=book))
        assert checked == {
            "cases":4, "runs":8, "images":20, "correct":{"global":1,"tiles":2},"same_rows_as_frozen":True}
        if regenerate:
            env = dict(os.environ,HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
            target = root/"fresh"
            command = [str(cpu),"-B","-X","utf8",str(book/"research/reading/smolvlm-cards-20261210.py"),
                       "--model-dir",str(ROOT/".references/part16-instruction/smolvlm"),"--output-dir",str(target)]
            subprocess.run(command,check=True,cwd=book,env=env,stdout=subprocess.DEVNULL)
            assert json.loads(subprocess.check_output(check+["--run",str(target)],cwd=book))==checked
            assert digest(target/"answers.json")==digest(book/"research/reading/smolvlm-cards-20261210.json")
    return dict(zip_sha256=bundle["sha256"], members=len(expected), frozen=checked, fresh_cpu_runs=8 if regenerate else 0)


def report(folder, ui):
    normal = read(HERE/(STEM+"-build.json"))
    frozen = stage.verify(folder) if folder else normal
    ordinary = prod.DIST
    prod.DIST = folder/"pages" if folder else ordinary
    links = prod.check()
    assert links["page_count"]==533 and not links["mismatches"] and not links["unresolved_body_targets"]
    media = import_module("shelf-edition-assets")
    catalog = read(prod.CATALOG)
    assets = media.audit(prod.DIST,catalog)
    if folder:
        assert assets==media.audit(ordinary,catalog)
    assets.pop("pages")
    search = read(HERE/(STEM+"-index.json"))
    queries = search["priorChecks"]+len(search["hits"])
    assert queries==537
    archives = read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")
    assert archives["archives"]==158 and not archives["missing"]
    data = dict(commit=frozen["commit"], pages=links["page_count"], kinds=links["kinds"], body=links["body_local_links"],
                fragments=links["local_fragments"], assets=assets, queries=queries, archive_count=archives["archives"], ui=ui)
    if folder:
        files=import_module("pages-rehearsal").compare_downloads(folder,normal,frozen)
        assert files["checked_zip_targets"]==158
        data.update(files=files,uploaded=read(folder/"manifest.json")["uploaded"])
    write(HERE/(STEM+("-staged.json" if folder else "-ordinary.json")),data)
    print(data["pages"],queries,data["body"],ui["download"],flush=True)


def preview(cli, folder):
    folder = folder.resolve(strict=True)
    receipt = stage.verify(folder)
    work = ROOT/"tmp/smol-staged-browser"
    work.mkdir(exist_ok=True)
    with (work/"server.log").open("wb") as log:
        command = ["node",str(ROOT/"node_modules/vite/bin/vite.js"),"preview","--config","preview.config.mjs",
                   "--host","127.0.0.1","--port","4268","--strictPort","--outDir",str(folder/"pages")]
        proc = subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
        try:
            url = "http://127.0.0.1:4268/llm-from-zero/zh-cn/labs/smolvlm-views"
            for _ in range(150):
                if proc.poll() is not None:
                    raise RuntimeError("Staged preview exited. See "+str(work/"server.log"))
                try:
                    with urlopen(url,timeout=2) as response:
                        assert sha256(response.read()).hexdigest()==digest(folder/"pages/zh-cn/labs/smolvlm-views.html")
                    break
                except URLError:
                    time.sleep(.2)
            else:
                raise TimeoutError(url)
            ui = browser(cli,folder)
            ui["manifest_sha256"] = receipt["manifest_sha256"]
            write(HERE/(STEM+"-staged-browser.json"),ui)
            report(folder,ui)
            subprocess.run(["node","--max-old-space-size=6144",str(HERE/"search-parts-pages.mjs"),str(folder),STEM],
                           cwd=ROOT,check=True,timeout=600)
            queries = read(HERE/(STEM+"-pages.json"))
            assert queries["probes"]==537 and not queries["changedTop16"]
            pagers = import_module("course-pagers").verify(cli,folder,STEM)
            write(HERE/(STEM+"-pagers.json"),pagers)
        finally:
            proc.terminate()
            proc.wait(timeout=30)


if __name__=="__main__":
    assert __debug__
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["bind","stage","browser","report","preview"])
    parser.add_argument("--cli")
    parser.add_argument("--folder",type=Path)
    args=parser.parse_args()
    evidence=HERE/(STEM+("-staged-browser.json" if args.folder else "-ordinary-browser.json"))
    if args.action=="bind":
        bind()
    elif args.action=="stage":
        stage.build()
    elif args.action=="preview":
        preview(args.cli,args.folder)
    elif args.action=="browser":
        write(evidence,browser(args.cli,args.folder))
    else:
        report(args.folder,read(evidence))
