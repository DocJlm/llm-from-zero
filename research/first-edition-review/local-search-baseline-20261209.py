"""Measure repeat openings of the same local search UI within one document per viewport."""
import json
import secrets
import subprocess
import sys
from pathlib import Path
from part17_reader_zip import ROOT,HERE,read,write,digest

WORK=ROOT/".references/local-search-baseline-20261209"
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"
SCRIPT=Path(__file__).with_suffix(".js")


def browser(width,theme):
    work=WORK/str(width)
    work.mkdir(exist_ok=True,parents=True)
    data=dict(root=URL,width=width,theme=theme)
    flow=work/"timings.js"
    flow.write_text(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(data)),"utf8")
    cmd=["node",sys.argv[1],"-s=read-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=120)
        r=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=190)
        (work/"timings.log").write_bytes(r.stdout+b"\n"+r.stderr)
        if r.returncode or not r.stdout.strip().startswith(b"{"):
            raise RuntimeError((r.stdout+r.stderr).decode("utf8","replace")[:1300])
        report=json.loads(r.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not report["errors"],report["errors"]
    assert len(report["steps"])==6
    asset=read(ROOT/"research/proof-pages-v1/production-search.json")["asset"]
    found,=report["resources"]
    assert asset["name"]==found["file"] and asset["bytes"]==found["decoded"]
    assert digest(ROOT/"docs/.vitepress/dist/assets/chunks"/found["file"])==asset["sha256"]
    print(width,found,[s["hitMs"] for s in report["steps"]],flush=True)
    return report


if __name__=="__main__":
    assert __debug__
    runs=[browser(w,t) for w,t in [(320,"dark"),(1280,"light")]]
    write(SCRIPT.with_suffix(".json"),dict(build=read(HERE/"minimax-readers-build.json")["commit"],runs=runs))
