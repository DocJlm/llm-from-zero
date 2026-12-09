"""Check production search, anchors, code passed to a clipboard substitute, and reader download."""
from pathlib import Path
import subprocess
import secrets
import hashlib
import runpy
import sys
import json
from part17_reader_zip import ROOT,HERE,read,write,digest

SCRIPT=Path(__file__).with_suffix(".js")
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"


def check(width,theme):
    work=ROOT/".references/service-20261210"/"browser"/str(width)
    work.mkdir(parents=True,exist_ok=True)
    out=ROOT/"output/playwright"/("part13-network" if "--dock" in sys.argv[2:] else "part13-network-initial")
    out.mkdir(parents=True,exist_ok=True)
    data=dict(root=URL,width=width,theme=theme,out=out.as_posix(),work=work.as_posix())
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
    assert [r["title"] for r in result["copies"]]==["locate","diagnose","loopback","ready","metrics"]
    for entry in result["copies"]:
        code=entry.pop("actual").strip()
        assert code in listings,entry["title"]
        entry["sha256_trimmed"]=hashlib.sha256(code.encode()).hexdigest()
    result["shots"]={s:digest(out/s) for s in result["shots"]}
    result["zip"]=digest(work/"reader.zip")
    assert result["zip"]==read(HERE/"part13-bundle.json")["sha256"]
    print(width,result["hits"],flush=True)
    return result


if __name__=="__main__":
    assert __debug__
    book=runpy.run_path(str(HERE/"part02-workflow.py"))
    listings={s.strip() for name in ("python-install-environments","../13-inference-deployment/model-service")
              for s in book["fences"](name)}
    assert sys.argv[2:] in ([],["--dock"])
    stem="part13-dock" if sys.argv[2:] else "part13-network"
    report=dict(commit=read(HERE/(stem+"-build.json"))["commit"],script=digest(SCRIPT),
                scope="本地生产构建，桌面 Chromium 三组视口。截获写入剪贴板的文本，与正文代码块比对，忽略两端空白。未测试系统剪贴板权限或手机真机。",
                runs=[check(w,t) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]])
    write(HERE/(stem+"-browser.json"),report)
