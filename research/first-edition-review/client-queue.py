"""Check both new section anchors, visible text, copy payload and ZIP download."""
from importlib import import_module
import json
from pathlib import Path
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

measure=import_module("client-queue-data")
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"
STEM="client-queue"
WORK=ROOT/".references"/STEM
OUT=ROOT/"output/playwright"/STEM
SCRIPT=Path(__file__).with_suffix(".js")


def browser(cli,width,theme,data):
    work=WORK/str(width)
    work.mkdir(parents=True,exist_ok=True)
    cfg=dict(url=URL+"/course/13-inference-deployment/benchmark",
             width=width,theme=theme,work=work.as_posix(),out=OUT.as_posix(),code=measure.listing("python"),expected=measure.listing("text"))
    flow=work/"check.js"
    flow.write_bytes(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)).encode())
    cmd=["node",cli,"-s=queue-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=120)
        result=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=190)
        (work/"run.log").write_bytes(result.stdout+result.stderr)
        if result.returncode or not result.stdout.lstrip().startswith(b"{"):
            raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[:1550])
        run=json.loads(result.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not run["errors"] and run["shots"] and len(run["layouts"])==7 and run["copyMatches"]
    run["shots"]={s:digest(OUT/s) for s in run["shots"]}
    for archive in (measure.CPU,measure.EXP):
        assert digest(work/archive.name)==data["inputs"][archive.relative_to(ROOT).as_posix()]
    run["downloads"]={a.name:digest(work/a.name) for a in (measure.CPU,measure.EXP)}
    print(width,theme,run["downloads"],flush=True)
    return run


if __name__=="__main__":
    assert __debug__
    build=read(HERE/(STEM+"-build.json"))
    data=read(HERE/(STEM+"-data-3.12.4.json"))
    assert build["exit"]==0 and data["inputs"]["research/first-edition-review/client-queue-data.py"]==digest(Path(measure.__file__))
    assert data["inputs"][measure.DOC.relative_to(ROOT).as_posix()]==digest(measure.DOC)
    OUT.mkdir(parents=True,exist_ok=True)
    runs=[browser(sys.argv[1],w,t,data) for w,t in [(320,"dark"),(390,"light"),(1280,"light")]]
    write(SCRIPT.with_suffix(".json"),dict(commit=build["commit"],script=digest(SCRIPT),
          driver=digest(Path(__file__)),runs=runs,
          scope="第 1311 节。模拟视口，两个标题、七档字号、脚本与输出、复制按钮和两包下载。捕获传给剪贴板的字符串，未写入系统剪贴板。"))
