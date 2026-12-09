"""Exercise 70 splits, accessibility, responsive layout and ZIP delivery on the local site."""
import json
import secrets
import subprocess
import sys
from pathlib import Path
from part17_reader_zip import ROOT,HERE,read,write,digest

WORK=ROOT/".references/part03-reader-20261210"
OUT=ROOT/"output/playwright/math-reader"
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"
SCRIPT=Path(__file__).with_suffix(".js")


def browser(width,theme):
    work=WORK/str(width)
    work.mkdir(exist_ok=True,parents=True)
    data=dict(root=URL,width=width,theme=theme,out=OUT.as_posix(),work=work.as_posix(),cases=read(HERE/"math-reader-bundle.json")["cases"])
    flow=work/"reader.js"
    flow.write_text(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(data)),"utf8")
    cmd=["node",sys.argv[1],"-s=read-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=120)
        r=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=190)
        (work/"reader.log").write_bytes(r.stdout+b"\n"+r.stderr)
        if r.returncode or not r.stdout.strip().startswith(b"{"):
            raise RuntimeError((r.stdout+r.stderr).decode("utf8","replace")[:1300])
        report=json.loads(r.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not report["errors"],report["errors"]
    assert len(report["shots"])==3 and len(report["seen"])==76 and set(report["seen"])==set(range(1,71))
    report["zip_sha256"]=digest(work/f"reader-{width}.zip")
    assert report["zip_sha256"]==read(HERE/"math-reader-bundle.json")["sha256"]
    report["shots"]={name:digest(OUT/name) for name in report["shots"]}
    print(width,len(report["seen"]),flush=True)
    return report


if __name__=="__main__":
    assert __debug__
    OUT.mkdir(exist_ok=True,parents=True)
    runs=[browser(w,t) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]]
    write(SCRIPT.with_suffix(".json"),dict(build=read(HERE/"math-reader-build.json")["commit"],runs=runs))
