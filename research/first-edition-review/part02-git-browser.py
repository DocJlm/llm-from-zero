"""Exercise lesson 208 against actual three-way observations and visit the 207 exercise."""
from pathlib import Path
import subprocess
import secrets
import sys
import json
from part17_reader_zip import ROOT,HERE,read,write,digest

SCRIPT=Path(__file__).with_suffix(".js")
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"


def check(width,theme):
    work=ROOT/".references/part03-reader-20261210/git208"/str(width)
    work.mkdir(parents=True,exist_ok=True)
    out=ROOT/"output/playwright/part02-git"
    out.mkdir(parents=True,exist_ok=True)
    data=dict(root=URL,width=width,theme=theme,out=out.as_posix(),cases=read(HERE/"part02-git.json")["cases"])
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
    assert len(result["hits"])==2 and not result["errors"]
    assert len(result["seen"])==17 and set(result["seen"])==set(range(8))
    result["shots"]={s:digest(out/s) for s in result["shots"]}
    print(width,len(result["seen"]),flush=True)
    return result


if __name__=="__main__":
    assert __debug__
    report=dict(commit=read(HERE/"part02-git-build.json")["commit"],script=digest(SCRIPT),
                runs=[check(w,t) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]])
    write(SCRIPT.with_suffix(".json"),report)
