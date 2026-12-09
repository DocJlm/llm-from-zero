"""Compare the frozen dialog steps and inspect all requests for split search assets."""
from importlib import import_module
from pathlib import Path
import json
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

BASE=import_module("local-search-baseline-20261209")
WORK=ROOT/".references/search-parts"
OUT=ROOT/"output/playwright/search-parts"
STEM=Path(__file__).stem
# Collect extra resource entries after all original measurements are complete.
EXTRA="""  const files=await page.evaluate(()=>performance.getEntriesByType('resource')
    .filter(r=>r.name.includes('/assets/search/')).map(r=>({
      name:r.name.split('/llm-from-zero/').pop(),start:r.startTime,end:r.responseEnd,
      encoded:r.encodedBodySize,decoded:r.decodedBodySize})))
  return {width,theme,steps,errors,files,...metadata}"""


def timing(saved,index):
    original=BASE.SCRIPT
    assert saved["script"]==digest(original)
    base=original.read_text("utf8")
    marker="  return {width,theme,steps,errors,...metadata}"
    assert base.count(marker)==1
    BASE.SCRIPT=WORK/"timing.js"
    BASE.SCRIPT.write_bytes(base.replace(marker,EXTRA).encode())
    runs=[]
    for i,before in enumerate(saved["runs"]):
        BASE.WORK=WORK/"timing"/str(i)
        result=BASE.browser(before["width"],before["theme"])
        assert result["browser"]==before["browser"]
        for u,v in zip(before["steps"],result["steps"],strict=True):
            assert all(u[k]==v[k] for k in ("operation","cycle","query","target"))
        first,second=result["steps"][:2]
        first_names=set(index["plan"][first["query"]])
        all_names=first_names | set(index["plan"][second["query"]])
        files=result["files"]
        assert sorted(r["name"] for r in files)==sorted(all_names)
        assert all(r["start"]>=first["startMs"]-1 for r in files)
        assert {r["name"] for r in files if r["end"]<second["startMs"]}==first_names
        manifest,=result["resources"]
        assert manifest["startMs"]>=first["startMs"]-1
        result["first_bytes"]=manifest["encoded"]+sum(r["encoded"] for r in files if r["name"] in first_names)
        result["both_bytes"]=manifest["encoded"]+sum(r["encoded"] for r in files)
        runs.append(result)
    return dict(script=digest(original),driver=digest(Path(__file__)),runs=runs,
                scope="保留原计时步骤，结束后追加分组资源观测。first_bytes 含清单和首次查询的分组编码响应正文。both_bytes 再计入第二次查询取到的分组，重开没有额外请求。")


def check(cli,kind,width,index):
    work=WORK/(kind+str(width))
    for folder in (work,OUT):
        folder.mkdir(exist_ok=True,parents=True)
    script=HERE/(STEM+"-"+kind+".js")
    config=dict(root=BASE.URL,width=width,fail=width==320,out=OUT.as_posix(),plan=index["plan"])
    flow=work/"browser.js"
    flow.write_bytes(script.read_text("utf8").replace("__CONFIG__",json.dumps(config)).encode())
    cmd=["node",cli,"-s=parts-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",BASE.URL+"/"],check=True,capture_output=True,timeout=100)
        proc=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=120)
        (work/"run.log").write_bytes(proc.stdout+proc.stderr)
        if proc.returncode or not proc.stdout.strip().startswith(b"{"):
            raise RuntimeError((proc.stdout+proc.stderr).decode("utf8","replace")[:1650])
        data=json.loads(proc.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not data["errors"],data["errors"]
    data["script"]=digest(script)
    data["shots"]={s:digest(OUT/s) for s in data["shots"]}
    return data


if __name__=="__main__":
    assert __debug__
    cli,mode=sys.argv[1:]
    index=read(HERE/(STEM+"-index.json"))
    asset=read(HERE.parent/"proof-pages-v1/production-search.json")["asset"]
    build=read(HERE/(STEM+"-build.json"))
    assert build["exit"]==0 and asset==index["asset"]
    WORK.mkdir(exist_ok=True,parents=True)
    if mode=="timing":
        detail=timing(read(HERE/"search-status-timing.json"),index)
    elif mode=="states":
        limited=check(cli,mode,360,index)
        failure=check(cli,mode,320,index)
        prior=read(HERE/"search-status.json")
        assert limited["rule"]==prior["limited"]["rule"]
        assert limited["href"]==failure["href"]==prior["limited"]["href"]
        assert limited["resource"]["decoded"]==asset["bytes"] and limited["resource"]["file"]==asset["name"]
        assert all(s["value"]=="70" and s["noResults"] for s in (limited,failure))
        files=limited["files"]
        names={f["name"] for f in files}
        assert set(index["plan"][limited["query"]])<=names<=set(index["plan"][limited["query"]]+index["plan"]["GPU显存"])
        assert len(names)==len(files)
        limited["all_bytes"]=limited["resource"]["encoded"]+sum(f["encoded"] for f in files)
        print(limited["totalMs"],limited["all_bytes"],len(files),failure["expected"])
        detail=dict(limited=limited,failure=failure,
                    scope="首页就绪后对本地 Chromium 限速，关闭重开并换词。深色另一次只拦截主索引，恢复网络后刷新。均用回车进入 Lab10 并查无结果状态。")
    else:
        assert mode=="race"
        detail=check(cli,mode,360,index)
        print(detail["retained"],detail["target"],detail["failures"])
        detail["scope"]="本地嵌套课程页延迟一个文件，换词后再放行。另截获一次分组响应替换为错误字节，核对完整性拦截、错误提示、键盘行为和原页重试。"
    write(HERE/(STEM+"-"+mode+".json"),dict(commit=build["commit"],asset=asset,**detail))
