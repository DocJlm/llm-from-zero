"""Run five frozen GLM-family exercises with their unmodified command line and diagnostic controls."""
import ast
from pathlib import Path
import json
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile
from part17_reader_zip import HERE, ROOT, digest, read, write

PY=ROOT/".venv-dense/Scripts/python.exe"
PAGES=read(HERE/"lab-deliverables.json")["materials"]
SLUGS=["glmv-curriculum-sampling","glm5-async-credit","bebop-rejection","sao-credit","mhc-mixing"]


def measure(work,slug):
    url,=PAGES[slug]["packages"]
    expected=PAGES[slug]["packages"][url]["sha256"]
    archive=work/"bundle.zip"
    with urlopen("http://127.0.0.1:4270/llm-from-zero/"+url,timeout=45) as reply:
        archive.write_bytes(reply.read())
    assert digest(archive)==expected==digest(ROOT/"docs/public"/url)
    lab=Path(url).parent
    number=int(lab.name[:3])
    with ZipFile(archive) as z:
        assert z.testzip() is None and all(work in (work/p).resolve().parents for p in z.namelist())
        z.extractall(work)
    path,=work.rglob("run.py")
    assert digest(path)==digest(ROOT/lab/"run.py")
    ver=2 if number==131 else 1
    src=ROOT/"docs/public"/lab
    reference=src/f"cpu-reference-v{ver}.json"
    saved=path.parent/("results/reference-v1.json" if number==130 else f"cpu-run-v{ver}/results.json")
    assert digest(saved)==digest(reference)
    base=work if number<134 else path.parent
    def execute(out,flags=(),extra=()):
        cli=[PY,"-B","-X","utf8",*flags,path.relative_to(base),"--out",out,*extra]
        return subprocess.run(cli,cwd=base,capture_output=True,timeout=300)
    target="labs/runs/my-run.json" if number==130 else "labs/runs/my-cpu-run" if number==131 else "labs/runs/my-run" if number==132 else "my-sao-credit" if number==134 else "my-run"
    p=execute(target)
    assert p.returncode==0,p.stderr[-450:]
    output=base/target
    result=output if number==130 else output/"results.json"
    assert read(result)==read(reference),(slug,digest(result),digest(reference))
    if number!=130:
        prov=read(output/"provenance.json")
        assert prov["results_sha256"]==digest(result)
    r=dict(archive=expected,script=digest(path),report=digest(result),original=digest(reference),
           same_bytes=digest(result)==digest(reference),assertions_in_source=sum(
               isinstance(n,ast.Assert) for n in ast.walk(ast.parse(path.read_bytes()))))
    # Only an expendable, newly created marker is ever used as the collision probe.
    marker=base/"canary"
    marker.write_bytes(b"untouched")
    collision=execute("canary")
    r.update(collision_exit=collision.returncode,marker_intact=marker.read_bytes()==b"untouched")
    opt=execute("optimized",["-O"])
    r.update(optimized_exit=opt.returncode,optimized_artifact=(base/"optimized").exists())
    if number==130:
        altered=read(path.parent/"case-v1.json")
        altered["observed_valid_fractions"][0]="3/2"
        write(work/"invalid.json",altered)
        normal=execute("reject.json",extra=["--case","invalid.json"])
        optimized=execute("unchecked.json",["-O"],["--case","invalid.json"])
        r["outside_range"] = dict(normal=normal.returncode,optimized=optimized.returncode,
                reason=normal.stderr.decode().strip().splitlines()[-1] if normal.returncode else None,
                checks=read(work/"unchecked.json")["checks"] if not optimized.returncode else None)
    return r


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    evidence=dict(checker=digest(Path(__file__)),runs={})
    for name in SLUGS:
        with TemporaryDirectory() as directory:
            row=measure(Path(directory).resolve(),name)
            evidence["runs"][name]=row
            print(name,{k:v for k,v in row.items() if k not in ("archive","script","report","original")},flush=True)
    write(Path(__file__).with_suffix(".json"),evidence)
