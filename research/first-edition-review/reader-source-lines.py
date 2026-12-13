"""Check the line bounds in rendered links against the referenced public text. Stream only."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from datetime import datetime,timezone
from hashlib import sha1
from importlib import import_module
from pathlib import Path
import json
import re
import time
from urllib.parse import urlsplit

import requests

scan=import_module("reader-link-http")
LINE=re.compile(r"L([1-9]\d*)(?:-L([1-9]\d*))?")


def raw(url):
    if re.fullmatch(r"https://github.com/[^/]+/[^/]+/blob/[^/]+/.+",url):
        return url.replace("github.com/","raw.githubusercontent.com/",1).replace("/blob/","/",1)
    if re.fullmatch(r"https://huggingface.co/(?:spaces/|datasets/)?[^/]+/[^/]+/blob/[^/]+/.+",url):
        return url.replace("/blob/","/resolve/",1)
    raise ValueError(url)


def limits(work):
    grouped=defaultdict(set)
    for url,refs in scan.links(work,"normal",scan.read(scan.CAT)).items():
        if urlsplit(url).hostname not in ("github.com","huggingface.co"):
            continue
        for _,anchor in refs:
            match=LINE.fullmatch(anchor)
            if match:
                start,end=int(match[1]),int(match[2] or match[1])
                assert start<=end
                grouped[url].add((start,end))
    return grouped


def visit(session,url):
    result=dict(url=url,time=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    try:
        session.cookies.clear()
        with session.get(raw(url),stream=True,timeout=(10,30)) as response:
            result.update(status=response.status_code)
            if response.status_code!=200:
                return result
            data=bytearray()
            for part in response.iter_content(chunk_size=65536):
                data.extend(part)
                if len(data)>8<<20:
                    return dict(result,error="size_limit")
            if not data or data.lstrip().lower().startswith((b"<!doctype html",b"<html")):
                return dict(result,error="not_source")
            data.decode("utf8")
            length=data.count(b"\n")+int(not data.endswith(b"\n"))
            result.update(lines=length,bytes=len(data),sha256=scan.digest(data),
                          git=sha1(f"blob {len(data)}\0".encode()+data).hexdigest())
    except (UnicodeError,requests.RequestException) as err:
        result["error"]=type(err).__name__
    return result


def check(work,cache,proxy):
    receipt=cache/"lines.log"
    history=[json.loads(l) for l in receipt.read_text("utf8").splitlines()] if receipt.is_file() else []
    grouped=limits(work)
    live={r["url"]:r for r in history if "lines" in r}
    assert live.keys()<=grouped.keys()
    print("targets",len(grouped),sum(map(len,grouped.values())),flush=True)
    with requests.Session() as session:
        session.trust_env=False
        if proxy:
            session.proxies.update(http=proxy,https=proxy)
        session.headers.update({"User-Agent":"llm-from-zero textbook citation checker/1.0","Accept-Encoding":"identity"})
        for url in sorted(grouped):
            if url in live:
                continue
            row=visit(session,url)
            with receipt.open("a",encoding="utf8",newline="\n") as f:
                f.write(json.dumps(row,ensure_ascii=False)+"\n")
            if row.get("status")==429:
                raise RuntimeError("Rate limit, stop")
            live[url]=row
            if len(live)%50==0:
                print(len(live),flush=True)
            time.sleep(1.2 if "github.com" in url else 3.5)
    print("status",Counter((q.get("status"),q.get("error")) for q in live.values()))
    print("unverified or out of bounds",[(k,v.get("lines"),max(b for _,b in grouped[k])) for k,v in live.items()
          if v.get("lines",0)<max(b for _,b in grouped[k])])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path)
    p.add_argument("cache",type=Path)
    p.add_argument("--proxy")
    a=p.parse_args()
    check(a.work,a.cache,a.proxy)
