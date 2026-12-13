"""Check reader downloads, source anchors, and ZIP routing on the seven changed pages."""
from pathlib import Path
import sys
import json
from collections import Counter
from html import unescape
from importlib import import_module
import re
from part17_reader_zip import HERE,ROOT,digest,read,write

run=import_module("kimi-sparse").exercise
script=HERE/"zip-notices-ui.js"
toc=HERE/"zip-notices-inventory.json"
sources=ROOT/"docs/public/notices"
docs=[dict(name=dest,file=source) for dest,source in [
    ("experiment-packages.txt","experiment-packages.txt"),("LICENSE.md","BOOK-LICENSE.txt"),
    ("THIRD_PARTY_NOTICES.md","THIRD_PARTY_NOTICES.txt")]]


def links(file):
    return [unescape(s) for s in re.findall(r'<a\b[^>]*?\shref="([^"]+)"',file.read_text("utf8"))]


def check(work,kind,port,cli):
    assert kind in ("normal","pages")
    stamp=work/f"notice-{kind}.json"
    info=read(stamp)
    assert not info["completeSite"] and not info["deployable"] and not info["uploaded"]
    assert info["driver"]==digest(HERE/"zip-notices-preview.mjs")
    catalog=read(ROOT/"docs/.vitepress/theme/data/catalog.json")
    entries={"zh-cn/"+p["slug"]+".md":p["link"].lstrip("/") for p in catalog}
    base=f"http://127.0.0.1:{port}/llm-from-zero/"
    targets=[entries[p] for p in info["html"] if p!="zh-cn/resources/index.md"]
    assert len(targets)==6
    zip_records=read(HERE/"code-review-downloads.json")["files"]
    active=read(toc)["active"]
    assert {r["path"]:r["sha256"] for r in active}=={r["path"]:r["sha256"] for r in zip_records}
    delivery={r["path"]:r["delivery"] for r in active}
    counts=Counter()
    for page,expected in info["html"].items():
        file=page.removesuffix(".md")+".html"
        rendered=work/kind/file
        assert digest(rendered)==expected
        anchors=links(rendered)
        assert "https://github.com/DocJlm/llm-from-zero" in anchors
        if entries[page] in targets:
            assert anchors.count("/llm-from-zero/zh-cn/resources/#lab-package-notices")==1,page
        else:
            assert 'id="lab-package-notices"' in rendered.read_text("utf8")
        local=set()
        for row in zip_records:
            if file not in row["from_pages"]:
                continue
            name=row["path"]
            moved=kind=="pages" and delivery[name]=="attachment"
            href=("https://github.com/DocJlm/llm-from-zero/releases/download/first-edition-rehearsal/"+Path(name).name
                  if moved else "/llm-from-zero/"+name)
            local.add(href)
            counts["rehearsal" if moved else "local"]+=1
        assert local=={a for a in anchors if a.endswith(".zip")},(page,local)
    for key,sha in read(toc)["outputs"].items():
        assert info["notices"]["notices/"+key]==sha==digest(sources/key)
    config=dict(work=work.resolve().as_posix(),kind=kind,base=base,downloads=docs,targets=targets)
    runner=work/(kind+"-package-notices.js")
    runner.write_text(script.read_text("utf8").replace("__CONFIG__",json.dumps(config,ensure_ascii=False)),"utf8")
    result=run(cli,runner)
    write(work/f"{kind}-browser.json",result)
    # Chromium requests an origin-root icon for a bare text document. It is
    # outside /llm-from-zero/. Keep it explicit, and require the actual book icon.
    from urllib.request import build_opener,ProxyHandler
    with build_opener(ProxyHandler({})).open(base+"favicon.svg",timeout=20) as res:
        assert res.status==200 and res.read()==(ROOT/"docs/public/favicon.svg").read_bytes()
    result["book_icon"]=digest(ROOT/"docs/public/favicon.svg")
    root_icon=f"http://127.0.0.1:{port}/favicon.ico"
    outside=[event for event in result["errors"] if isinstance(event,list) and len(event)==3
             and "404 (Not Found)" in event[0] and event[1:]==[root_icon,base+"notices/experiment-packages.txt"]]
    result["text_document_origin_icon"]=outside
    result["errors"]=[e for e in result["errors"] if e not in outside]
    assert not result["errors"],result["errors"][:5]
    for width,row in zip([320,1280],result["visits"],strict=True):
        assert row["width"]==width and row["count"]==len(active) and row["encoding"]=="UTF-8"
        assert [r["path"] for r in row["routes"]]==targets
        row["image"]=digest(work/row["screenshot"])
        hashes={}
        for item,saved in zip(docs,row["saved"],strict=True):
            dest=item["name"]
            assert saved==f"{kind}-{width}-{dest}"
            path=sources/item["file"] if dest.endswith(".txt") else ROOT/dest
            assert digest(path)==digest(work/saved)
            hashes[dest]=digest(path)
        row["hashes"]=hashes
    report=dict(commit=info["commit"],mode=kind,port=port,local_only=True,full_site=False,uploaded=False,
                files={p.name:digest(p) for p in [script,Path(__file__),HERE/"kimi-sparse.py",toc]},
                stamp=digest(stamp),routes=counts,building=info,**result)
    write(HERE/f"zip-notices-{kind}.json",report)
    print(kind,counts,len(targets),[len(v["saved"]) for v in result["visits"]])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    check(Path(sys.argv[1]),sys.argv[2],int(sys.argv[3]),sys.argv[4])
