"""Check both tie preferences in the built page using the project's Playwright CLI."""
from importlib import import_module
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

REF=import_module("split-ties-reference")
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"
WORK=ROOT/".references/split-ties"
OUT=ROOT/"output/playwright/split-ties"
SCRIPT=Path(__file__).with_suffix(".js")


def browser(cli,width,theme):
    work=WORK/str(width)
    work.mkdir(parents=True,exist_ok=True)
    listing, = re.findall(r"^\x60{3}python\n(.*?)^\x60{3}",REF.DOC.read_text("utf8"),re.S|re.M)
    config=dict(root=URL,width=width,theme=theme,out=OUT.as_posix(),work=work.as_posix(),
                cases=[REF.reference(0),REF.reference(1)],listing=listing)
    flow=work/"reader.js"
    flow.write_bytes(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(config)).encode())
    cmd=["node",cli,"-s=ties-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=110)
        result=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=240)
        (work/"run.log").write_bytes(result.stdout+result.stderr)
        if result.returncode or not result.stdout.strip().startswith(b"{"):
            raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[:1650])
        row=json.loads(result.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not row["errors"], row["errors"]
    assert set(row["seen"])==set(range(1,141)) and len(row["shots"])==2
    row["shots"]={name:digest(OUT/name) for name in row["shots"]}
    exercise=REF.probe(work/"reader.zip")
    assert exercise==read(HERE/"split-ties-reference.json")
    row["zip_sha256"]=exercise["zip_sha256"]
    print(width,len(row["seen"]),exercise["stdout"],flush=True)
    return row


if __name__=="__main__":
    assert __debug__
    build=read(HERE/"split-ties-build.json")
    assert build["exit"]==0
    OUT.mkdir(parents=True,exist_ok=True)
    reports=[browser(sys.argv[1],w,t) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]]
    write(SCRIPT.with_suffix(".json"),dict(commit=build["commit"],script=digest(SCRIPT),runner=digest(Path(__file__)),
          runs=reports,scope="第 312 节锚点进入 Lab10，核默认值、单选键盘操作、按钮跳转、逐项查表和回退、状态文字、最大字号、追问与 ZIP 下载后复算。seen 中 1 至 70 是平票猜 0，71 至 140 是平票猜 1 的对应分法。仅测桌面浏览器模拟视口。"))
