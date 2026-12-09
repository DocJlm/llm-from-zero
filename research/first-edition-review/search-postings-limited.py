"""Run an interrupted search in a throttled browser session on local preview only."""
from pathlib import Path
import json
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT, HERE, read, write, digest

SCRIPT=Path(__file__).with_suffix(".js")
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"


def run(cli):
    work=ROOT/".references/search-postings/limited"
    out=ROOT/"output/playwright/search-postings"
    for d in (work,out):
        d.mkdir(exist_ok=True,parents=True)
    data=dict(root=URL,width=360,out=out.as_posix())
    flow=work/"limited.js"
    flow.write_bytes(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(data)).encode())
    cmd=["node",cli,"-s=limited-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=100)
        r=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=120)
        (work/"check.log").write_bytes(r.stdout+r.stderr)
        if r.returncode or not r.stdout.strip().startswith(b"{"):
            raise RuntimeError((r.stdout+r.stderr).decode("utf8","replace")[:1050])
        result=json.loads(r.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not result["errors"] and result["matchedRules"]==1
    assert result["opened"]["value"]=="70" and result["opened"]["width"]<=result["width"]
    assert result["target"].endswith(result["opened"]["hash"])
    asset=read(HERE.parent/"proof-pages-v1/production-search.json")["asset"]
    assert asset["bytes"]==result["resource"]["decoded"] and asset["name"]==result["resource"]["file"]
    shots={p:digest(out/p) for p in ("loading.png","result.png")}
    return dict(commit=read(HERE/"search-postings-build.json")["commit"],script=digest(SCRIPT),
                shots=shots,scope="本地 Chromium 仿真。首页就绪后才限速，首次请求途中关闭再开并换词。命中后撤销限制，键盘进入实验。",**result)


if __name__=="__main__":
    assert __debug__
    data=run(sys.argv[1])
    write(Path(__file__).with_suffix(".json"),data)
    print(data["totalMs"],data["resource"],data["pending"][:110],data["opened"])
