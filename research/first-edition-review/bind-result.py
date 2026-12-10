"""Check both new section anchors, visible text, copy payload and ZIP download."""
from importlib import import_module
import json
from pathlib import Path
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

measure=import_module("bind-result-data")
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"
STEM="bind-result"
WORK=ROOT/".references"/STEM
OUT=ROOT/"output/playwright"/STEM
SCRIPT=Path(__file__).with_suffix(".js")


def browser(cli,width,theme,data):
    work=WORK/str(width)
    work.mkdir(parents=True,exist_ok=True)
    cfg=dict(url=URL+"/course/15-applications/agent-control-loop",
             width=width,theme=theme,work=work.as_posix(),out=OUT.as_posix(),code=measure.listing("python"),expected=measure.listing("text"))
    flow=work/"check.js"
    flow.write_bytes(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)).encode())
    cmd=["node",cli,"-s=bind-"+secrets.token_hex(4)]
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
    meta=read(HERE/"part15-control-bundle.json")
    archive=work/"assistant-workbook.zip"
    assert digest(archive)==meta["sha256"]==digest(ROOT/meta["archive"])
    for (case,row),(a,b) in zip(data["probe"]["saved"].items(),run["cells"],strict=True):
        item=row["observed"]
        assert a.startswith(case+" 查") and item["query"] in a
        if item["status"]=="found":
            args=row["next_proposal"]["arguments"]
            assert a==f'{case} 查“{item["query"]}”，找到 {item["doc_id"]}，版本 {item["revision"]}'
            assert b==f'读 {args["doc_id"]}，版本 {args["revision"]}'
        else:
            assert item["status"]=="end" and b=="提交资料不足的说明"
    run["download"]=digest(archive)
    print(width,theme,run["download"],flush=True)
    return run


if __name__=="__main__":
    assert __debug__
    build=read(HERE/(STEM+"-build.json"))
    data=read(HERE/(STEM+"-data.json"))
    assert build["exit"]==0 and data["runner"]==digest(Path(measure.__file__))
    assert data["document"]==digest(measure.DOC)
    OUT.mkdir(parents=True,exist_ok=True)
    runs=[browser(sys.argv[1],w,t,data) for w,t in [(320,"dark"),(390,"light"),(1280,"light")]]
    write(SCRIPT.with_suffix(".json"),dict(commit=build["commit"],script=digest(SCRIPT),
          driver=digest(Path(__file__)),runs=runs,
          scope="第 1511 节。模拟视口，两个标题、七档字号、脚本与输出、复制按钮和表格、实验包下载。捕获传给剪贴板的字符串，未写入系统剪贴板。"))
