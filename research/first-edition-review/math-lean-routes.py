"""Exercise every catalog route with math twice, using real initial loads and synthetic in-site links."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

JS=Path(__file__).with_suffix(".js")
WORK=ROOT/".references/math-lean/routes"
BUILD=HERE/"math-lean-build.json"
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn/"


def plan():
    catalog=read(ROOT/"docs/.vitepress/theme/data/catalog.json")
    links={r["slug"]:r["link"] for r in catalog}
    info=read(HERE/"math-lean-ssr-before.json")
    rows=[(k,n) for k,(n,h) in info["formulas"].items() if n]
    assert len(rows)==428 and all(links[k]=="/zh-cn/"+k for k,n in rows)
    return [list(a+b) for a,b in zip(rows,rows[1:]+rows[:1])]


def group(cli,j,rows):
    work=WORK/str(j)
    work.mkdir(parents=True,exist_ok=True)
    cfg=dict(root=URL,width=360 if j%2==0 else 1280,theme="dark" if j%2==0 else "light",rows=rows)
    script=work/"check.js"
    script.write_bytes(JS.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)).encode())
    key=dict(commit=read(BUILD)["commit"],flow=digest(script),driver=digest(Path(__file__)))
    output=work/"record.json"
    if output.exists() and read(output)["key"]==key:
        return read(output)
    cmd=["node",cli,"-s=mathnav-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open","about:blank"],capture_output=True,timeout=100,check=True)
        p=subprocess.run(cmd+["--raw","run-code","--filename",str(script)],capture_output=True,timeout=200)
        (work/"browser.log").write_bytes(p.stdout+p.stderr)
        if p.returncode or not p.stdout.lstrip().startswith(b"{"):
            raise RuntimeError((j,(p.stdout+p.stderr).decode("utf8","replace")[:700]))
        result=json.loads(p.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert "failed" not in result and not result["errors"],(j,result.get("failed"),result["errors"][:3])
    result.update(key=key,width=cfg["width"],theme=cfg["theme"])
    verify(rows,result)
    write(output,result)
    print(j,len(rows),flush=True)
    return result


def verify(rows,result):
    assert not result["errors"] and len(result["checks"])==2*len(rows)
    for i,(k,n,b,m) in enumerate(rows):
        for offset,(slug,count) in enumerate(((k,n),(b,m))):
            check=result["checks"][2*i+offset]
            assert check["spa"]==bool(offset) and check["key"]==slug
            assert check["script"] and check["stable"] and not check["wrong"]
            assert check["ssr"]==check["count"]==count


if __name__=="__main__":
    assert __debug__
    rows=plan()
    batches=[rows[i:i+24] for i in range(0,len(rows),24)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        groups=list(pool.map(lambda pair:group(sys.argv[1],*pair),enumerate(batches)))
    for batch,g in zip(batches,groups,strict=True):verify(batch,g)
    direct={r["key"]:r["hash"] for g in groups for r in g["checks"] if not r["spa"]}
    links={r["key"]:r["hash"] for g in groups for r in g["checks"] if r["spa"]}
    assert len(direct)==len(links)==428 and links==direct
    write(JS.with_suffix(".json"),dict(commit=read(BUILD)["commit"],script=digest(JS),driver=digest(Path(__file__)),
        groups=groups,scope="428 个包含公式的目录页各直接载入一次，另经临时注入的站内链接进入一次。按组交替两种视口，核对公式 DOM、页脚本类型和同文档导航。未验证所有可见链接或所有交互。"))
