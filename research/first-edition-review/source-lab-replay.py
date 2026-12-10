"""Run the source-linked examples that have no direct ZIP on this edition's lab page."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html import unescape
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from part17_reader_zip import HERE, ROOT, digest, read, write

CATALOG = ROOT / "docs/.vitepress/theme/data/catalog.json"
DOWNLOADS = ROOT / "research/reader-archive-audit-v1/production-downloads.json"
# Run from a book root. Each target is newly created by the example itself.
OPTIONS = {14:"--output-dir",18:"--out",19:"--out",22:"--out",24:"--output",
           31:"--out",33:"--out",35:"--out",36:"--out",38:"--output",40:"--output",42:"--output",
           45:"--output",46:"--output",47:"--output",48:"--output"}
FILE_OUTPUT = {38,40,42,45,46,47}
STANDARD_LIBRARY = {18,19,22,24,42}


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def run(python, stdlib, work, report_file):
    environment = {**os.environ,"PYTHONUTF8":"1","PYTHONDONTWRITEBYTECODE":"1","OMP_NUM_THREADS":"1",
                   "MKL_NUM_THREADS":"1","HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1","CUDA_VISIBLE_DEVICES":""}
    version_code = ("import json,sys,numpy,torch; print(json.dumps(dict(python=sys.version.split()[0],"
                    "numpy=numpy.__version__,torch=torch.__version__,cuda=torch.version.cuda)))")
    versions = json.loads(subprocess.check_output([python,"-c",version_code],env=environment))
    assert versions["python"].startswith("3.12.") and versions["torch"]=="2.8.0+cpu"
    assert versions["numpy"]=="2.5.3" and versions["cuda"] is None
    plain_code = ("import sys,json,importlib.metadata as m; print(json.dumps([sys.version.split()[0],"
                  "[d.metadata['Name'] for d in m.distributions()]]))")
    plain = json.loads(subprocess.check_output([stdlib,"-c",plain_code],env=environment))
    assert plain == [versions["python"],[]],plain
    pages = [p for p in read(CATALOG) if p["kind"]=="lab"]
    linked = {page for f in read(DOWNLOADS)["files"] for page in f["from_pages"]}
    selected = [p for p in pages if "zh-cn/"+p["slug"]+".html" not in linked]
    head = git("rev-parse","HEAD").decode().strip()
    assert not git("status","--porcelain","--","labs")
    specs = "".join(head+":"+p["code"]+"\n" for p in pages)
    kinds = subprocess.check_output(["git","cat-file","--batch-check=%(objecttype)"],
                                    cwd=ROOT,input=specs.encode()).decode().splitlines()
    entries = []
    for page,obj in zip(pages,kinds,strict=True):
        path = page["code"]
        assert obj in ("tree","blob")
        url = f"https://github.com/DocJlm/llm-from-zero/{obj}/main/{path}"
        html = (ROOT/"docs/.vitepress/dist/zh-cn"/(page["slug"]+".html")).read_text("utf8")
        hrefs = {unescape(a) for a in re.findall(r'<a\b[^>]*?href="([^"]+)"',html)}
        assert page["codeLink"]==url and url in hrefs and page["hardware"],page["slug"]
        entries.append(dict(page=page["slug"],code=path,kind=obj,
                            direct_zip="zh-cn/"+page["slug"]+".html" in linked))
    work.mkdir(parents=True,exist_ok=False)

    def exercise(page):
        source = Path(page["code"])
        folder = source if (ROOT/source).is_dir() else source.parent
        number = int(folder.name.split("-")[0])
        code = source/"run.py" if source==folder else source
        interpreter = stdlib if number in STANDARD_LIBRARY else python
        book = work/folder.name
        files = [Path(n.decode()) for n in git("ls-files","-z","--",folder.as_posix()).split(b"\0") if n]
        for file in files:
            dest = book/file
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/file,dest)
            assert digest(dest)==digest(ROOT/file)
        def invoke(label, args):
            result = subprocess.run([str(interpreter),"-B","-X","utf8",*args],cwd=book,env=environment,
                                    capture_output=True,timeout=180)
            for name, data in [("stdout",result.stdout),("stderr",result.stderr)]:
                (book/(label+"."+name)).write_bytes(data)
            if result.returncode:
                raise RuntimeError(f"{folder.name} {label}: "+result.stderr.decode("utf8","replace")[-1600:])
            return dict(args=args,exit=result.returncode,stdout_sha256=sha256(result.stdout).hexdigest(),
                        stderr_sha256=sha256(result.stderr).hexdigest())
        target = "generated.json" if number in FILE_OUTPUT else "generated"
        program = invoke("example",[code.as_posix(),OPTIONS[number],target])
        output = book/target
        products = [output] if output.is_file() else sorted(output.rglob("*"))
        outputs = {p.relative_to(book).as_posix():digest(p) for p in products if p.is_file()}
        assert outputs
        command = None
        tests = []
        embedded = []
        if number==47:
            checked = read(output)["checks"]
            embedded = checked["checks"]
            assert embedded and len(embedded)==checked["passed"]
        else:
            check, = [p.relative_to(book) for p in (book/folder).glob("check*.py")]
            command = invoke("check",[check.as_posix()])
            log = (book/"check.stderr").read_text("utf8")
            count = re.search(r"^Ran (\d+) tests? in ",log,re.M)
            assert count and log.rstrip().endswith("OK"),(number,log[-500:])
            tests = re.findall(r"^(test_\w+) \(",log,re.M)
            passed = re.findall(r"\.\.\. ok$",log,re.M)
            assert len(tests)==len(passed)==int(count[1]) and len(set(tests))==len(tests),(number,len(tests),count[1])
        saved = invoke("saved",[(folder/"verify_saved.py").as_posix(),"generated/report.json"]) if number==48 else None
        print(number,len(tests),len(embedded),list(outputs),flush=True)
        return dict(slug=page["slug"],lab=number,git_tree=git("rev-parse",head+":"+folder.as_posix()).decode().strip(),
                    tracked_files=len(files),hardware=page["hardware"],stdlib_only=number in STANDARD_LIBRARY,example=program,tests=tests,
                    check=command,embedded_checks=embedded,outputs=outputs,verify_saved=saved)

    assert {int(Path(p["code"]).parts[1].split("-")[0]) for p in selected}==set(OPTIONS)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(exercise,selected))
    result = dict(source_commit=head, catalog_sha256=digest(CATALOG),download_inventory=digest(DOWNLOADS),
                  versions=versions,stdlib_environment=plain,lab_pages=len(pages),pages_with_direct_zip=len(pages)-len(selected),
                  source_entries=entries,
                  examples=len(results),unit_tests=sum(len(r["tests"]) for r in results),
                  embedded_checks=sum(len(r["embedded_checks"]) for r in results),runs=results,
                  scope="Original CPU entry points copied from Git-tracked lab paths. No weight downloads or GPU runs. Checks are local, fixture and mechanism specific.")
    write(report_file,result)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("python",type=Path)
    parser.add_argument("stdlib",type=Path,help="Same Python version in an environment without installed packages.")
    parser.add_argument("work",type=Path,help="New directory for copied reader sources and output.")
    parser.add_argument("--report",type=Path,default=HERE/"source-lab-replay-20261211.json")
    args=parser.parse_args()
    run(args.python.resolve(strict=True),args.stdlib.resolve(strict=True),args.work.resolve(),args.report)
