"""Recheck Lab123 V1 in a fresh extraction, using only original imports and no model."""
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from zipfile import ZipFile

from part17_reader_zip import ROOT, read, write, digest

LAB = Path("labs/123-assistant-research")
ZIP = ROOT/"docs/public"/LAB/"assistant-research-v1.zip"
SHA = "6726fab79ad57686a0f66bbcfbcb73cd93a6f9922748a01462e4f5f304b33c48"
RETRIEVAL = LAB/"results/retrieval-v1"
MEASUREMENT = LAB/"results/evidence-measurement-v1"


def stage(dst):
    if not __debug__ or digest(ZIP) != SHA:
        raise ValueError("enable assertions and use V1")
    dst.mkdir(parents=True)
    different = []
    with ZipFile(ZIP) as z:
        names = z.namelist()
        assert len(names) == len(set(names)) == 2091 and z.testzip() is None
        manifest = dst/"MANIFEST.json"
        manifest.write_bytes(z.read(manifest.name))
        files = read(manifest)["files"]
        assert len(files) == 2090 and {f["path"] for f in files} | {manifest.name} == set(names)
        for row in files:
            name = row["path"]
            target = (dst/name).resolve()
            assert target.is_relative_to(dst)
            target.parent.mkdir(exist_ok=True,parents=True)
            with target.open("xb") as f:
                f.write(z.read(name))
            assert target.stat().st_size == row["bytes"] and digest(target) == row["sha256"]
            if row["source"] is None:
                assert name in {"START.txt","SOURCES.txt","PACKAGE-SCOPE.txt"}
                continue
            assert row["source"] == name
            src = ROOT/name
            if not src.is_file() or digest(src) != row["sha256"]:
                different.append(name)
    data = dict(zip=SHA,manifest=digest(manifest),members=2091,source_differences=different,
                runner=digest(Path(__file__)),python=platform.python_version(),
                pillow=version("pillow"),jsonschema=version("jsonschema"),commands=[])
    write(dst.parent/"receipt.json",data)
    assert all(n.endswith(".md") and n.startswith("docs/") for n in different),different
    print("staged",len(files)+1,"differences",different,flush=True)
    return data


def run(root):
    dst = root/"extract"
    receipt = stage(dst)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1")
    for key in ("PYTHONPATH","PYTHONHOME","PYTHONOPTIMIZE"):
        env.pop(key,None)
    def invoke(name, file, *args, refusal=False):
        cmd = ["-B","-X","utf8",(LAB/file).as_posix(),*args]
        with (root/(name+".log")).open("xb") as log:
            proc = subprocess.run([sys.executable,*cmd],cwd=dst,env=env,stdout=log,
                                  stderr=subprocess.STDOUT,timeout=900)
        path = root/(name+".log")
        receipt["commands"].append(dict(name=name,args=cmd,exit=proc.returncode,log=digest(path)))
        write(root/"receipt.json",receipt)
        print(name,proc.returncode,path.read_text(encoding="utf8",errors="replace")[-170:],flush=True)
        if refusal:
            assert proc.returncode and b"output already exists" in path.read_bytes()
        else:
            proc.check_returncode()
    invoke("tests","test_packing_v1.py")
    assert b"Ran 6 tests" in (root/"tests.log").read_bytes() and (root/"tests.log").read_bytes().strip().endswith(b"OK")
    out = "labs/runs/my-assistant-reader-check"
    invoke("reader","reader_check_v1.py","--output",out)
    assert read(dst/out/"report.json")["passed"]
    def inventory():
        return {p.relative_to(dst/out).as_posix():digest(p) for p in (dst/out).rglob("*") if p.is_file()}
    before = inventory()
    invoke("existing","reader_check_v1.py","--output",out,refusal=True)
    assert inventory()==before
    receipt["protected_reader_files"] = len(before)
    prepared = (LAB/"prepared-v2").as_posix()
    invoke("retrieval","run_retrieval_v1.py","--prepared",prepared,"--output","fresh-retrieval")
    invoke("measurement","measure_evidence_v1.py","--prepared",prepared,
           "--run","fresh-retrieval","--output","fresh-measurement")
    print("replay complete",flush=True)


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
