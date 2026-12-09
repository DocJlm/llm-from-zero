"""Compare the same bookmarked passages through clean and shared links in isolated CLI sessions."""
from pathlib import Path
import json
import secrets
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

STEM="reading-address"
BASE="http://127.0.0.1:4267/llm-from-zero/zh-cn"
SLUGS=["resources/memory-ledger","course/16-multimodal/flow-matching","models/kimi-linear",
       "papers/kimi-linear","labs/faithful-cells","resources/memory-ledger","resources/memory-ledger"]


def run(cli,phase,script=None):
    assert phase in ("before","after")
    stem="flow-tracking" if phase=="before" else STEM
    build=read(HERE/(stem+"-build.json"))
    assert build["exit"]==0
    hashes={r["slug"]:r["html_sha256"] for r in read(HERE.parent/"proof-pages-v1/production-math.json")["files"]}
    pages={}
    for slug in [*SLUGS,"reading"]:
        pages[slug]=digest(ROOT/("docs/.vitepress/dist/zh-cn/"+slug+".html"))
        assert hashes[slug]==pages[slug]
    work=ROOT/".references"/STEM/(script.stem if script else phase)
    shots=ROOT/"output/playwright"/STEM
    work.mkdir(exist_ok=True,parents=True)
    shots.mkdir(exist_ok=True,parents=True)
    src=script or Path(__file__).with_suffix(".js")
    dest=work/"test.js"
    cfg=dict(root=BASE,slugs=SLUGS,phase=phase,out=shots.as_posix())
    dest.write_bytes(src.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)).encode())
    cmd=["node",cli,"-s=address-"+secrets.token_hex(4)]
    try:
        subprocess.run([*cmd,"open","about:blank"],check=True,capture_output=True,timeout=100)
        p=subprocess.run([*cmd,"--raw","run-code","--filename",str(dest)],capture_output=True,timeout=310)
        (work/"result.log").write_bytes(p.stdout+p.stderr)
        assert not p.returncode and p.stdout.lstrip().startswith(b"{"),(p.stdout+p.stderr)[:1500]
        result=json.loads(p.stdout)
    finally:
        subprocess.run([*cmd,"close"],capture_output=True,timeout=60)
    assert not result["errors"],result["errors"]
    result.update(commit=build["commit"],pages=pages,script=digest(src),
                  screens={f:digest(shots/f) for f in result["screens"]})
    return result


def verify(r,phase):
    assert [(c["width"],c["slug"]) for c in r["cases"]]==[(w,s) for w in (360,1280) for s in SLUGS]
    print("old record",r["legacy"],"anchor",r["anchor"])
    for c in r["cases"]:
        print(c["width"],c["slug"],c["suffix"],len(c["links"]),c["delta"],c["reopened"])
    if phase=="after":
        old=read(HERE/(STEM+"-before.json"))
        assert r["script"]==old["script"]
        for c,b in zip(r["cases"],old["cases"],strict=True):
            assert all(c[k]==b[k] for k in ("slug","suffix","width","index"))
            assert c["before"]["excerpt"]==b["before"]["excerpt"]
            path="/llm-from-zero/zh-cn/"+c["slug"]
            assert c["links"]==[path] and c["delta"]<=2 and c["reopened"]<=2
            for entries in (c["stored"],c["final"]):
                item,=entries
                assert item["key"]==item["path"]==path and item["heading"]
        assert "旧进度 3" in r["legacy"]["label"] and r["legacy"]["at"]==2090
        assert 70<=r["anchor"]["top"]<=210
    else:
        assert any(not c["links"] for c in r["cases"])


if __name__=="__main__":
    assert __debug__
    cli,phase=sys.argv[1:]
    result=run(cli,phase)
    verify(result,phase)
    write(HERE/(STEM+"-"+phase+".json"),result)
