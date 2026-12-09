"""Local HTML and navigation probes. Do not dereference any GitHub release link."""
from pathlib import Path
import subprocess
import secrets
import sys
import json
from part17_reader_zip import ROOT,HERE,read,write,digest

SCRIPT=Path(__file__).with_suffix(".js")
URL="http://127.0.0.1:4268/llm-from-zero/zh-cn"


def check(width,theme):
    work=ROOT/".references/part03-reader-20261210/routes"/str(width)
    work.mkdir(parents=True,exist_ok=True)
    lab=read(HERE/"math-reader-bundle.json")
    data=dict(root=URL,width=width,theme=theme,work=work.as_posix(),cases=lab["cases"])
    flow=work/"links.js"
    flow.write_text(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(data)),"utf8")
    cmd=["node",sys.argv[1],"-s=book-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=90)
        r=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=210)
        (work/"run.log").write_bytes(r.stdout+b"\n"+r.stderr)
        if r.returncode or not r.stdout.strip().startswith(b"{"):
            raise RuntimeError((r.stdout+r.stderr).decode("utf8","replace")[:1200])
        result=json.loads(r.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    result["download_sha256"]=digest(work/"download.zip")
    assert result["download_sha256"]==lab["sha256"]
    assert result["verified"]==70 and not result["errors"] and not result["external"]
    print(width,result["verified"],flush=True)
    return result


if __name__=="__main__":
    assert __debug__
    report=dict(commit=read(HERE/"pages-rehearsal-v2-build.json")["commit"],script=digest(SCRIPT),
                runs=[check(w,t) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]])
    write(SCRIPT.with_suffix(".json"),report)
