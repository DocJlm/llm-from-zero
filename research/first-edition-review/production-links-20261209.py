"""Inspect the rendered static catalog. Does not prove external URLs, client behavior or teaching quality."""
from collections import Counter
from html import unescape
from pathlib import Path
import re
from urllib.parse import unquote, urljoin, urlsplit

from part17_reader_zip import ROOT, HERE, read, digest, write

BASE = "/llm-from-zero"
CATALOG = ROOT/"docs/.vitepress/theme/data/catalog.json"
DIST = ROOT/"docs/.vitepress/dist"
TYPES = {"lab":("code","hardware"),"paper":("originalTitle","originalUrl"),
         "model":("family","versions","sourceChecked")}


def targets(html,kind):
    tag,name = ("div","prerequisite-line") if kind=="prior" else ("nav","related-reading")
    part = re.search('<'+tag+'[^>]*class="'+name+'"[^>]*>(.*?)</'+tag+'>',html,re.S)
    return [unescape(x) for x in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',part[1])] if part else []


def check():
    pages=read(CATALOG)
    live={p["id"]:BASE+p["link"] for p in pages}
    byid={p["id"]:p for p in pages}
    assert len(live)==len(set(live.values()))==len(pages)
    expected={p["slug"]+".html" for p in pages}
    actual={f.relative_to(DIST/"zh-cn").as_posix() for f in (DIST/"zh-cn").rglob("*.html")}
    assert actual==expected,(actual-expected,expected-actual)
    ids={}
    links=[]
    counts=Counter()
    exceptions=[]
    issues=[]
    for p in pages:
        name=p["id"]
        file=DIST/"zh-cn"/(p["slug"]+".html")
        text=file.read_text(encoding="utf8")
        url=live[name]
        ids[url]={unescape(s) for s in re.findall(r'\sid="([^"]+)"',text)}
        main=re.search(r'<main\b[^>]*>(.*?)</main>',text,re.S)
        if main:
            counts["rendered_main"]+=1
            for item in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',main[1]):
                href=unescape(item)
                address=urlsplit(urljoin(url,href))
                if not address.netloc and not address.scheme and address.path.startswith(BASE+"/zh-cn/"):
                    links.append((name,address.path.removesuffix(".html"),unquote(address.fragment)))
        if p["kind"]=="navigation":
            continue
        for key in ("id","title","description","order","part","related",*TYPES.get(p["kind"],())):
            if not p.get(key):
                issues.append([name,"missing",key])
        if not p.get("sources"):
            exceptions.append(name)
        for source in p.get("sources",[]):
            assert source["title"] and source["url"] and source["version"]
            counts["source_entries"]+=1
        priors=p.get("prerequisites",[])
        counts["nonidentical_labels"]+=sum(x["title"]!=byid[x["id"]]["title"] for x in priors)
        for key,wanted in [("prior",[live[x["id"]] for x in priors]),("related",[live[i] for i in p["related"]])]:
            if key=="related" and p.get("codeLink"):
                assert (ROOT/p["code"]).exists()
                counts["code_links"]+=1
                wanted.append(p["codeLink"])
            got=[urljoin(url,h) for h in targets(text,key)]
            if wanted!=got:
                issues.append([name,key,wanted,got])
            counts[key]+=len(wanted)
    missing=[]
    for name,path,fragment in links:
        target=path if path in ids else path+'/' if path+'/' in ids else path.removesuffix('/index')+'/'
        if target not in ids or (fragment and fragment not in ids[target]):
            missing.append([name,path,fragment])
    counts["related"]-=counts["code_links"]
    return dict(build=read(HERE/"part17-lab124-build.json")["commit"],catalog=digest(CATALOG),
                checker=digest(Path(__file__)),kinds=Counter(p["kind"] for p in pages),
                checked=dict(counts),page_count=len(pages),body_local_links=len(links),
                local_fragments=sum(bool(s[2]) for s in links),sources_empty=exceptions,
                mismatches=issues,unresolved_body_targets=missing,
                scope="static SSR catalog pages and their prerequisite and related anchors, plus local Chinese page hrefs in main. Distinct labels may be intentional abbreviations. No source freshness, third-party endpoints or client interactions checked.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result=check()
    print(result["kinds"],result["checked"],result["body_local_links"],result["local_fragments"])
    print("metadata and linked lists",len(result["mismatches"]),str(result["mismatches"][:1])[:285])
    print("body",len(result["unresolved_body_targets"]),result["unresolved_body_targets"][:4])
    write(Path(__file__).with_suffix(".json"),result)
