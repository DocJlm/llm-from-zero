"""Check both new section anchors, visible text, code listings and ZIP download."""
from importlib import import_module
import json
from pathlib import Path
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

measure=import_module("save-race-data")
intro=ROOT/"docs/zh-cn/course/05-text-language/unicode-and-utf8.md"


def listing(doc,anchor,kind):
    s=doc.read_text("utf8").split("{#"+anchor+"}",1)[1]
    fence=chr(96)*3
    return s.split(fence+kind+"\n",1)[1].split(fence,1)[0].rstrip()
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"
STEM="text-limits"
WORK=ROOT/".references"/STEM
OUT=ROOT/"output/playwright"/STEM
SCRIPT=Path(__file__).with_suffix(".js")


def browser(cli,width,theme,data):
    work=WORK/str(width)
    work.mkdir(parents=True,exist_ok=True)
    cfg=dict(url=URL+"/course/15-applications/delivering-a-debuggable-assistant",
             width=width,theme=theme,work=work.as_posix(),out=OUT.as_posix(),intro=URL+"/course/05-text-language/unicode-and-utf8",
             code=listing(intro,"utf16-units","python"),cmd=listing(measure.DOC,"title-budget","powershell"))
    flow=work/"check.js"
    flow.write_bytes(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)).encode())
    cmd=["node",cli,"-s=units-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=120)
        result=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=190)
        (work/"run.log").write_bytes(result.stdout+result.stderr)
        if result.returncode or not result.stdout.lstrip().startswith(b"{"):
            raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[:1550])
        run=json.loads(result.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not run["errors"] and run["shots"] and len(run["layouts"])==14 and run["listings"]
    run["shots"]={s:digest(OUT/s) for s in run["shots"]}
    archive=work/"assistant-workbook.zip"
    assert run["download"]==archive.name and digest(archive)==data["sha256"]
    run["download_sha256"]=digest(archive)
    print(width,theme,len(run["shots"]),run["download_sha256"],flush=True)
    return run


if __name__=="__main__":
    assert __debug__
    build=read(HERE/(STEM+"-build.json"))
    data=read(measure.MANIFEST)
    assert build["exit"]==0 and digest(ROOT/data["archive"])==data["sha256"]

    OUT.mkdir(parents=True,exist_ok=True)
    runs=[browser(sys.argv[1],w,t,data) for w,t in [(320,"dark"),(390,"light"),(1280,"light")]]
    write(SCRIPT.with_suffix(".json"),dict(commit=build["commit"],script=digest(SCRIPT),
          driver=digest(Path(__file__)),runs=runs,
          scope="第 501、1514 节互链、表格、两段代码、七档字号和 ZIP 实际下载。浏览器模拟视口，未操作系统剪贴板。"))
