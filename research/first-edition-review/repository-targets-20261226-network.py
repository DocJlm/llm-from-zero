"""Read only public website responses. Keep no webpage bodies or requests with credentials."""
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
from pathlib import Path
from urllib.parse import urlsplit
import json, time, os
import requests
scan=import_module("reader-link-http")
proxy=os.environ.get("CITATION_PROXY")
def visit(group):
    records=[]
    with requests.Session() as session:
        session.trust_env=False
        session.headers.update({"User-Agent":"llm-from-zero textbook citation checker/1.0","Accept-Encoding":"identity"})
        if proxy:
            session.proxies.update(http=proxy,https=proxy)
        for url in group:
            record=scan.check(session,url,65536)
            records.append(record)
            if record['outcome']=='rate_limit':
                break
            time.sleep(3.3 if urlsplit(url).hostname=="arxiv.org" else 1.5)
    return records


def check(urls):
    hosts=sorted(set(urlsplit(s).hostname for s in urls))
    assert all(scan.public(v) and not scan.own(v) for v in urls)
    groups=[[s for s in urls if urlsplit(s).hostname==host] for host in hosts]
    with ThreadPoolExecutor(max_workers=3) as pool:
        return [r for batch in pool.map(visit,groups) for r in batch]


def copies():
    data=scan.ROOT/"research/reading"
    roof,=[x for x in scan.read(data/"training-systems-roofline-acquisition.json")["sources"]
           if "auburn.edu/" in x.get("url","")]
    rrf=scan.read(data/"application-rerank-source-ledger.json")["records"][0]
    eliza=scan.read(data/"history-eliza-20261212.json")["paper"]
    sources=[(roof['url'],roof),(rrf['url'],rrf),
             ("https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf",rrf),
             (eliza['pdf'],eliza)]
    responses={v['url']:v for v in check([s for s,_ in sources])}
    out=[]
    for url,meta in sources:
        row=responses[url]
        row["expected"]=meta["sha256"]
        row["size"]=meta["bytes"]
        if row['outcome']=="pdf":
            with requests.Session() as session:
                session.trust_env=False
                if proxy:
                    session.proxies.update(http=proxy,https=proxy)
                session.headers.update({"User-Agent":"llm-from-zero textbook citation checker/1.0","Accept-Encoding":"identity"})
                current=scan.check(session,url,meta["bytes"]+1)
                row['body']=current
                row["equal"]=current.get("prefix")==meta["sha256"] and current["bytes"]==meta["bytes"]
        out.append(row)
    return out

def final_copy():
    rrf=scan.read(scan.ROOT/"research/reading/application-rerank-source-ledger.json")['records'][0]
    with requests.Session() as s:
        s.trust_env=False
        if proxy:
            s.proxies.update(https=proxy)
        s.headers.update({"User-Agent":"llm-from-zero textbook citation checker/1.0","Accept-Encoding":"identity"})
        row=scan.check(s, "https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf",rrf["bytes"]+1)
        row["equal"]=row.get("prefix")==rrf["sha256"] and row["bytes"]==rrf["bytes"]
        return row

def stanford(urls):
    from urllib.request import Request, ProxyHandler, build_opener, HTTPRedirectHandler
    from urllib.error import URLError
    from datetime import datetime,timezone
    from html import unescape
    import re
    class Direct(HTTPRedirectHandler):
        def redirect_request(self,*a,**kw):
            return None
    opener=build_opener(ProxyHandler({"https":proxy} if proxy else {}), Direct())
    result=[]
    for url in urls:
        if urlsplit(url).hostname!='nlp.stanford.edu':
            continue
        r=dict(url=url,time=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        result.append(r)
        try:
            req=Request(url,headers={"User-Agent":"llm-from-zero textbook citation checker/1.0","Accept-Encoding":"identity"})
            with opener.open(req,timeout=16) as stream:
                data=stream.read(70000)
                title=re.search(rb"<title\b[^>]*>(.*?)</title>",data,flags=re.I|re.S)
                r.update(status=stream.status,prefix=scan.digest(data),bytes=len(data),
                         title=unescape(title[1].decode("utf8","replace").strip()) if title else None)
        except URLError as e:
            r.update(error=type(e.reason).__name__,code=getattr(e,'code',None),
                     verification=getattr(e.reason,"verify_message",None))
            if not r.get("status"):
                break
        time.sleep(1.5)
    return result

if __name__ == "__main__":
    from sys import argv
    if not __debug__:
        raise ValueError("Enable assertions")
    logs=Path(argv[2]).resolve(strict=True)
    evidence=scan.HERE/'reader-links-evidence.json'
    targets=scan.read(evidence)['unconfirmed']
    if argv[1]=='prior':
        for name,task in [('recheck',lambda:check(targets)), ('copies',copies),
                          ('rrf',final_copy), ('stanford',lambda:stanford(targets))]:
            with (logs/(name+'.json')).open('x',encoding='utf8') as f:
                json.dump(task(),f,ensure_ascii=False)
    elif argv[1]=='current':
        responses=[scan.read(logs/(name+'.json')) for name in ['recheck','copies','rrf','stanford']]
        assert [r['url'] for r in responses[0]]==targets
        references=scan.read(logs/'references.json')
        assert references["prior"]==scan.digest(evidence.read_bytes())
        urls=references['new']
        assert all(urlsplit(u).query in ('','blobs=true') for u in urls)
        results=check(urls)
        result=dict(manifest=references['manifest'],program=scan.digest(Path(__file__).read_bytes()),
                    reader=scan.digest(Path(scan.__file__).read_bytes()),added_urls=urls,
                    observed=results,missing=sorted(set(urls)-{x["url"] for x in results}),
                    recheck=responses[0],secondary=responses[1],author=responses[2],
                    system_tls=responses[3])
        (logs/'network.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
        print([(r["url"],r["outcome"]) for r in results if r["outcome"] not in ("pdf","html","no_title")])
        print(len(urls),len(results),result["missing"])
    else:
        raise ValueError("Use prior or current")
