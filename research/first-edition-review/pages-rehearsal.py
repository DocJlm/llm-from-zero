"""Compare the local default site with the staged Pages site without contacting GitHub."""
import re
import sys
from collections import Counter
from html import unescape
from pathlib import Path
from urllib.parse import unquote,urljoin,urlsplit

from part17_reader_zip import ROOT,HERE,read,write,digest

HOST="https://docjlm.github.io"
BASE="/llm-from-zero/"
LINK=re.compile(r'<a\b[^>]*?\bhref="([^"]+)"',re.I)
NORMAL=ROOT/"docs/.vitepress/dist"


def inventory(path):
    return {f.relative_to(path).as_posix():f.stat().st_size for f in path.rglob("*") if f.is_file()}


def downloads(html,page):
    return [urljoin(HOST+BASE+page,unescape(h)) for h in LINK.findall(html)
            if urlsplit(unescape(h)).path.lower().endswith(".zip")]


def verify(folder):
    previous=read(HERE/"math-reader-final-build.json")
    stage=read(HERE/"pages-rehearsal-v2-build.json")
    assert previous["commit"]==stage["commit"]
    return compare_downloads(folder,previous,stage)


def compare_downloads(folder,previous,stage):
    assert previous["exit"]==stage["exit"]==0
    pages=folder/"pages"
    assets=folder/"release"
    data=read(folder/"manifest.json")
    plan=read(ROOT/"scripts/pages-downloads.json")
    source=read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")
    assert digest(folder/"manifest.json")==stage["manifest_sha256"]
    assert data["uploaded"] is False and data["tag"]=="first-edition-rehearsal"
    assert data["historicalOnly"]==plan["history"]
    assert not source["missing"] and len(source["files"])==source["archives"]
    local={x["path"]:x for x in source["files"]}
    omit={x["path"] for x in plan["history"]}
    assert not (omit & local.keys())
    rewrite={}
    deployed={}
    for entry in plan["release"]:
        path=entry["path"]
        assert entry["sha256"]==local[path]["sha256"]
        name=path.rsplit("/",1)[1]
        url=f"https://github.com/DocJlm/llm-from-zero/releases/download/{data['tag']}/{name}"
        assert {**entry,"name":name,"url":url} in data["release"]
        assert name not in deployed and not (pages/path).exists()
        rewrite[HOST+BASE+path]=url
        deployed[name]=entry["bytes"]
    assert deployed==inventory(assets) and sum(deployed.values())==data["releaseBytes"]
    assert len(deployed)==len(data["release"])==stage["assets"]
    normal=inventory(NORMAL)
    published=inventory(pages)
    assert sum(published.values())==data["bytes"]<=1_000_000_000 and len(published)==data["files"]
    assert (pages/"sitemap.xml").read_text("utf8").strip().endswith("</urlset>")
    assert not omit.intersection(published)
    assert {k for k in published if k.endswith(".zip")}=={k for k in local if HOST+BASE+k not in rewrite}
    assert {k for k in normal if k.endswith(".zip")}==set(local)|omit
    # The three auxiliary origin/contract Markdown pages are counted separately from the catalog.
    html={k for k in normal if k.endswith(".html")}
    assert html=={k for k in published if k.endswith(".html")}
    hits=Counter()
    table=[]
    targets=set()
    current={}
    for page in sorted(html):
        src=(NORMAL/page).read_text("utf8")
        out=(pages/page).read_text("utf8")
        expected=downloads(src,page)
        actual=downloads(out,page)
        assert [rewrite.get(h,h) for h in expected]==actual,(page,expected,actual)
        if not page.startswith("zh-cn/"):continue
        assert re.findall(r'\sid="([^"]+)"',src)==re.findall(r'\sid="([^"]+)"',out),page
        assert src.count('class="katex"')==out.count('class="katex"')
        replaced=[h for h in expected if h in rewrite]
        if replaced:
            key=page[:-5].replace("/","_")+".md."
            js,=[f for f in published if f.startswith("assets/"+key) and f.endswith(".js") and not f.endswith(".lean.js")]
            module=(pages/js).read_text("utf8")
            for h in replaced:
                assert rewrite[h] in module and BASE+h.split(BASE)[1] not in module,(page,h)
                assert 'href="'+rewrite[h]+'"' in out
                hits[h]+=1
            table.append(dict(page=page,client=js,assets=[rewrite[k].split("/")[-1] for k in replaced]))
        for before,after in zip(expected,actual,strict=True):
            if not before.startswith(HOST+BASE):continue
            path=unquote(urlsplit(before).path[len(BASE):])
            assert path in local and page in local[path]["from_pages"]
            targets.add(path)
            current.setdefault(path,set()).add(page)
    assert set(rewrite)==set(hits) and targets==set(local)
    for path,entry in local.items():
        assert current[path]==set(entry["from_pages"])
        file=(assets/path.split("/")[-1]) if HOST+BASE+path in rewrite else (pages/path)
        assert file.stat().st_size==entry["bytes"] and digest(file)==entry["sha256"],path
    return dict(default_build=previous["commit"],stage_start=stage["commit"],tag=data["tag"],
                site_manifest_sha256=digest(folder/"manifest.json"),plan_sha256=digest(ROOT/"scripts/pages-downloads.json"),
                site_files=len(published),site_bytes=sum(published.values()),original_bytes=sum(normal.values()),
                site_bytes_below_decimal_gb=1_000_000_000-sum(published.values()),
                html=len(html),catalog_html=sum(k.startswith("zh-cn/") for k in html),
                checked_zip_targets=len(targets),zip_bytes=sum(r["bytes"] for r in local.values()),
                site_zip_targets=len(local)-len(deployed),assets=len(deployed),asset_bytes=sum(deployed.values()),
                retained_history_outside_pages=len(omit),moved_anchors=sum(hits.values()),changed_pages=len(table),routes=table,
                scope="本地目录逐页比较 ZIP 锚点和目录页标识，逐包核验新位置 SHA-256，核分流链接所在完整客户端模块。未发布，未确认线上下载、网络或账户配额。")


if __name__=="__main__":
    assert __debug__
    folder=Path(sys.argv[1]).resolve(strict=True)
    assert folder.parent==(ROOT/"tmp").resolve() and folder.name.startswith("pages-")
    report=verify(folder)
    write(Path(__file__).with_suffix(".json"),report)
    print({k:v for k,v in report.items() if k!="routes"})
