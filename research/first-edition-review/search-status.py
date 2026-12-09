"""Probe the production dialog with an interrupted request and a single rejected import."""
from importlib import import_module
from pathlib import Path
import json
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SCRIPT=Path(__file__).with_suffix(".js")
POST=import_module("search-postings")
BASE=POST.baseline
OUT=ROOT/"output/playwright/search-status"


def browser(cli,fail,width):
    work=ROOT/".references/search-status"/str(width)
    for p in (work,OUT):
        p.mkdir(exist_ok=True,parents=True)
    flow=work/"status.js"
    data=dict(root=BASE.URL,width=width,fail=fail,out=OUT.as_posix())
    flow.write_bytes(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(data)).encode())
    cmd=["node",cli,"-s=status-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",BASE.URL+"/"],check=True,capture_output=True,timeout=100)
        r=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=140)
        (work/"last.log").write_bytes(r.stdout+r.stderr)
        if r.returncode or not r.stdout.strip().startswith(b"{"):
            raise RuntimeError((r.stdout+r.stderr).decode("utf8","replace")[:1500])
        result=json.loads(r.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not result["errors"] and result["value"]=="70" and result["noResults"],result["errors"]
    result["shots"]={s:digest(OUT/s) for s in result["shots"]}
    print(width,result["href"],result.get("totalMs"),result["expected"],flush=True)
    return result


if __name__=="__main__":
    assert __debug__
    build=read(HERE/"search-status-build.json")
    assert build["exit"]==0
    asset=read(HERE.parent/"proof-pages-v1/production-search.json")["asset"]
    if sys.argv[2]=="timing":
        saved=read(HERE/"search-postings-before.json")
        assert digest(BASE.SCRIPT)==saved["script"]
        runs=[]
        for i,original in enumerate(saved["runs"]):
            BASE.WORK=ROOT/".references/search-status/timing"/str(i)
            result=BASE.browser(original["width"],original["theme"])
            for a,b in zip(original["steps"],result["steps"],strict=True):
                assert all(a[k]==b[k] for k in ("cycle","operation","query","target"))
            assert original["browser"]==result["browser"]
            runs.append(result)
        write(HERE/"search-status-timing.json",dict(commit=build["commit"],asset=asset,script=digest(BASE.SCRIPT),
              runs=runs,scope=saved["scope"]))
    else:
        assert sys.argv[2]=="states"
        limited=browser(sys.argv[1],False,360)
        failure=browser(sys.argv[1],True,320)
        assert failure["href"]==limited["href"]==read(HERE/"search-postings-limited.json")["target"]
        assert limited["resource"]["decoded"]==asset["bytes"] and limited["resource"]["file"]==asset["name"]
        write(SCRIPT.with_suffix(".json"),dict(commit=build["commit"],asset=asset,script=digest(SCRIPT),
            limited=limited,failure=failure,
            scope="本地 Chromium。首页就绪后限速，搜索途中关闭换词，命中后解除限速。暗色窄屏只拦一次索引请求后撤销拦截并刷新。两次均按 Enter 进入 Lab10，调至 70，再查无结果提示。"))
