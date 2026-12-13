"""Anonymous, rate-limited checks of textbook anchors. No authentication, no writing to the server."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import time
from urllib.parse import urljoin, urlsplit, urldefrag, urlunsplit

import requests

OWN="https://github.com/DocJlm/llm-from-zero"
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CAT=ROOT/"docs/.vitepress/theme/data/catalog.json"
LIMIT=16384


def digest(raw):
    return sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def site_inputs(work,stem):
    assert re.fullmatch("[a-z0-9-]+",stem)
    source=read(HERE/(stem+"-index.json"))["localPreview"]
    assert source["deployable"] is False and source["uploaded"] is False
    for kind in ("normal","pages"):
        file=work/(kind+"-preview.json")
        assert digest(file.read_bytes())==source[kind] and read(file)["commit"]==source["commit"]
    assert read(HERE/(stem+"-checked.json"))["normal"]["static_links"]["catalog"]==digest(CAT.read_bytes())
    return source


def links(work,kind,rows):
    refs=defaultdict(list)
    for row in rows:
        page=work/kind/"zh-cn"/(row["slug"]+".html")
        html=page.read_text("utf8")
        for y in re.findall(r'<a\b[^>]*?\shref="([^"]+)"',html):
            target=unescape(y)
            if target.startswith(("http://","https://")):
                url,frag=urldefrag(target)
                refs[url].append((row["id"],frag))
    return refs


def own(url):
    return url==OWN or url.startswith(OWN+"/")


def public(url):
    p=urlsplit(url)
    return p.scheme in ("https","http") and p.hostname and not p.username and not p.password and (
        not p.port and re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}",p.hostname)
        and not p.hostname.endswith((".local",".internal",".localhost")))


def destination(url):
    parts=urlsplit(url)
    if re.search("signature=|x-amz-|signedheaders",parts.query,re.I):
        return parts.scheme+"://"+parts.netloc
    return urlunsplit((parts.scheme,parts.netloc,parts.path,"",""))


def check(session,url,limit=LIMIT):
    assert public(url) and not own(url)
    current=url
    out=dict(url=url,time=datetime.now(timezone.utc).isoformat(timespec="seconds"),redirects=[])
    try:
        for _ in range(7):
            session.cookies.clear()
            with session.get(current,stream=True,allow_redirects=False,timeout=(10,22)) as r:
                status=r.status_code
                out.update(status=status,final=destination(r.url))
                if r.is_redirect:
                    nxt=urljoin(r.url,r.headers["Location"])
                    if not public(nxt) or own(nxt) or (url.startswith("https:") and nxt.startswith("http:")):
                        return dict(out,outcome="stop_redirect")
                    out["redirects"].append([status,destination(nxt)])
                    current=nxt
                    continue
                if status==429 or (status==403 and r.headers.get("Retry-After")):
                    delay=r.headers.get("Retry-After","")
                    return dict(out,outcome="rate_limit",wait=int(delay) if delay.isdigit() else 180)
                data=bytearray()
                for part in r.iter_content(2048):
                    data.extend(part[:limit-len(data)])
                    if len(data)>=limit:
                        break
                title=re.search(rb"<title\b[^>]*>(.*?)</title>",data,re.I|re.S)
                text=" ".join(unescape(title[1].decode("utf8","replace")).split())[:240] if title else None
                mime=r.headers.get("Content-Type","").split(";")[0].lower()
                if status not in (200,206):
                    outcome="http_"+str(status)
                elif not data:
                    outcome="empty"
                elif r.headers.get("cf-mitigated")=="challenge" or re.search(
                        r"(?:just a moment|verify (?:you|your)|captcha|access denied|page not found|^404|^sign in|^log in|robot check|attention required|^request rejected|^not found)",text or "",re.I):
                    outcome="interstitial"
                elif data.startswith(b"%PDF-"):
                    outcome="pdf"
                elif "html" in mime:
                    outcome="html" if title else "no_title"
                else:
                    outcome="other"
                return dict(out,outcome=outcome,mime=mime,bytes=len(data),prefix=digest(data),title=text)
        return dict(out,outcome="redirect_limit")
    except requests.RequestException as err:
        return dict(out,outcome="transport_error",error=type(err).__name__)


def run(work,stem,cache,proxy):
    assert __debug__
    identity=site_inputs(work,stem)
    refs=links(work,"normal",read(CAT))
    public_refs=sorted(k for k in refs if not own(k))
    for k in public_refs:
        assert public(k)
        assert urlsplit(k).query in ("","blobs=true")
    inventory=dict(commit=identity["commit"],catalog=digest(CAT.read_bytes()),stamp=identity["normal"],
                   driver=digest(Path(__file__).read_bytes()),urls=public_refs)
    cache.mkdir(exist_ok=True,parents=True)
    meta=cache/"run.json"
    if meta.exists():
        assert read(meta)==inventory
    else:
        meta.write_text(json.dumps(inventory,indent=2)+"\n","utf8")
    groups=defaultdict(list)
    for key in public_refs:
        groups[urlsplit(key).hostname].append(key)
    print("start",len(public_refs),len(groups),flush=True)

    def group(entry):
        host,urls=entry
        rec=cache/(host+".jsonl")
        known={r["url"]:r for r in map(json.loads,rec.read_text("utf8").splitlines())} if rec.exists() else {}
        assert known.keys()<=set(urls)
        with requests.Session() as session:
            session.trust_env=False
            session.headers.update({"User-Agent":"llm-from-zero textbook citation checker/1.0","Accept-Encoding":"identity"})
            if proxy:
                session.proxies.update(http=proxy,https=proxy)
            interval=3.2 if host=="arxiv.org" else (1.2 if host=="github.com" else 0.85)
            for url in urls:
                if url in known:
                    continue
                row=check(session,url)
                with rec.open("a",encoding="utf8",newline="\n") as stream:
                    stream.write(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n")
                known[url]=row
                if row["outcome"]=="rate_limit":
                    print(host,"rate_limit",row["wait"],flush=True)
                    break
                if len(known)%100==0:
                    print(host,len(known),len(urls),flush=True)
                if url!=urls[-1]:
                    time.sleep(interval)
        return list(known.values())

    with ThreadPoolExecutor(max_workers=8) as pool:
        records=[x for batch in pool.map(group,sorted(groups.items(),key=lambda item:-len(item[1]))) for x in batch]
    print("responses",len(records),dict(Counter(r["outcome"] for r in records)),flush=True)
    if len(records)!=len(public_refs):
        raise RuntimeError("Incomplete. Respect retry delays and resume the same cache.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path)
    p.add_argument("stem")
    p.add_argument("cache",type=Path)
    p.add_argument("--proxy",default=None)
    a=p.parse_args()
    run(a.work,a.stem,a.cache,a.proxy)
