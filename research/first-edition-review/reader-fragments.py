"""Measure external section ids and PDF page bounds in memory. No remote JavaScript execution."""
from collections import defaultdict,Counter
from datetime import datetime,timezone
from html.parser import HTMLParser
from importlib import import_module
from pathlib import Path
from urllib.parse import unquote,urlsplit,urljoin,urldefrag
import sys
import time
import re
import json
import requests
import fitz

review=import_module("reader-link-review")
scan=review.scan


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
    def handle_starttag(self,tag,attrs):
        for key,value in attrs:
            if value and (key=="id" or (key=="name" and tag=="a")):
                self.ids.add(value)


def inventory(refs):
    result=defaultdict(set)
    for original,items in refs.items():
        u=review.REPAIRS.get(original,original)
        for _,f in items:
            if f and not review.linecheck.LINE.fullmatch(f):
                result[u].add(f)
    return result


def measure(session,url,frags):
    pdf=all(re.fullmatch(r"page=[1-9]\d*",f) for f in frags)
    host=urlsplit(url).hostname
    wrapper=pdf and host in ("github.com","huggingface.co") and "/blob/" in url
    current=review.linecheck.raw(url) if wrapper else url
    row=dict(url=url,time=datetime.now(timezone.utc).isoformat(timespec="seconds"),
             kind="pdf" if pdf else "html",fragments=sorted(frags),via_raw=wrapper)
    ceiling=(48 if pdf else 6)<<20
    try:
        for _ in range(7):
            assert scan.public(current) and not scan.own(current) and current.startswith("https:")
            session.cookies.clear()
            with session.get(current,timeout=(12,45),stream=True,allow_redirects=False) as resp:
                row.update(status=resp.status_code,final=scan.destination(resp.url))
                if resp.is_redirect:
                    current=urldefrag(urljoin(resp.url,resp.headers["Location"])).url
                    if not current.startswith("https:"):
                        return dict(row,error="downgrade")
                    continue
                if resp.status_code!=200:
                    return dict(row,error="http")
                data=bytearray()
                for part in resp.iter_content(64<<10):
                    data.extend(part)
                    if len(data)>ceiling:
                        return dict(row,error="oversized")
                row.update(bytes=len(data),sha256=scan.digest(data))
                if pdf:
                    if not data.startswith(b"%PDF-"):
                        return dict(row,error="no_pdf_signature")
                    with fitz.open(stream=data,filetype="pdf") as book:
                        row.update(pages=len(book))
                        missing=[f for f in frags if int(f[5:])>len(book)]
                else:
                    parser=Anchors()
                    parser.feed(data.decode("utf8","replace"))
                    parser.close()
                    row["ids"]=len(parser.ids)
                    missing=[f for f in frags if unquote(f) not in parser.ids]
                    if host=="github.com":
                        # GitHub prefixes some README ids. Do not assume that its JS scrolls to them.
                        row["prefixed"]=sorted(f for f in missing if "user-content-"+unquote(f) in parser.ids)
                return dict(row,missing=sorted(missing))
        return dict(row,error="too_many_redirects")
    except (ValueError,RuntimeError,requests.RequestException) as e:
        return dict(row,error=type(e).__name__)


def run(work,cache,proxy):
    groups=inventory(scan.links(work,"normal",scan.read(scan.CAT)))
    log=cache/"fragment-scan.log"
    seen=review.history([log]) if log.exists() else {}
    with requests.Session() as sess:
        sess.trust_env=False
        if proxy:
            sess.proxies.update(http=proxy,https=proxy)
        sess.headers.update({"User-Agent":"llm-from-zero textbook citation checker/1.0","Accept-Encoding":"identity"})
        for u,frags in sorted(groups.items(),key=lambda row:(min(row[1]).startswith("page="),row[0])):
            if u in seen and "missing" in seen[u][-1]:
                assert sorted(frags)==seen[u][-1]["fragments"]
                continue
            row=measure(sess,u,frags)
            with log.open("a",encoding="utf8",newline="\n") as f:
                f.write(json.dumps(row,ensure_ascii=False)+"\n")
            if row.get("status")==429:
                raise RuntimeError("Rate limited. Stop and wait.")
            time.sleep(3.6 if urlsplit(u).hostname in ("arxiv.org","huggingface.co") else 1.2)
    result=review.history([log])
    print(len(result),Counter((v[-1]["kind"],v[-1].get("error"),len(v[-1].get("missing",[]))) for v in result.values()))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3] if len(sys.argv)>3 else None)
