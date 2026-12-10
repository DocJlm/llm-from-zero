"""Read a bounded prefix of each public source cited in model-page frontmatter."""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from hashlib import sha256
from html import unescape
import json
from importlib import import_module
from pathlib import Path
import re
import time
from urllib.parse import urldefrag,urlsplit,urlunsplit

import requests

ROOT=Path(__file__).resolve().parents[2]
CATALOG=ROOT/"docs/.vitepress/theme/data/catalog.json"
LIMIT=16384


def public_address(url):
    parts=urlsplit(url)
    # Some public download links redirect to a temporary, signed CDN address.
    if parts.query and ("x-amz-" in parts.query.lower() or "signature=" in parts.query.lower()):
        return parts.scheme+"://"+parts.netloc
    return urlunsplit((parts.scheme,parts.netloc,parts.path,"",""))


def probe(client,url,cache,limit=LIMIT,tag=""):
    key=sha256(url.encode()).hexdigest()
    receipt=cache/(key+tag+".json")
    if receipt.is_file():
        row=json.loads(receipt.read_bytes())
        assert row["url"]==url
        return row
    row=dict(url=url,time=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    try:
        with client.get(url,stream=True,timeout=(10,20)) as response:
            chunks=[]
            count=0
            for chunk in response.iter_content(chunk_size=2048):
                chunks.append(chunk[:limit-count])
                count+=len(chunks[-1])
                if count>=limit or (tag and b"</title>" in b"".join(chunks).lower()):
                    break
            prefix=b"".join(chunks)
            (cache/(key+tag+".prefix")).write_bytes(prefix)
            s=prefix.decode("utf8","replace")
            title=re.search(r"<title\b[^>]*>(.*?)</title>",s,re.I|re.S)
            title=" ".join(unescape(title[1]).split())[:350] if title else None
            content_type=response.headers.get("Content-Type","").split(";")[0]
            final=public_address(response.url)
            status=response.status_code
            if status!=200 and status!=206:
                outcome="http_"+str(status)
            elif not prefix:
                outcome="empty"
            elif response.headers.get("cf-mitigated")=="challenge" or (title and re.search(
                    r"just a moment|verify (?:you|your)|captcha|access denied|page not found|^404|^sign in",title,re.I)):
                outcome="interstitial_or_error_page"
            elif prefix.startswith(b"%PDF-"):
                outcome="pdf_prefix"
            elif "html" in content_type and not title:
                outcome="html_prefix_without_title"
            elif "html" in content_type:
                outcome="html_title"
            else:
                outcome="other_prefix"
            row.update(status=status,final=final,redirects=[dict(status=r.status_code,url=public_address(r.url)) for r in response.history],
                       mime=content_type,title=title,prefix_bytes=len(prefix),prefix_sha256=sha256(prefix).hexdigest(),
                       outcome=outcome)
    except requests.RequestException as error:
        row.update(outcome="transport_error",error=type(error).__name__)
    receipt.write_bytes((json.dumps(row,ensure_ascii=False,indent=2)+"\n").encode())
    return row


def check(cache):
    cache.mkdir(parents=True,exist_ok=True)
    catalog=json.loads(CATALOG.read_bytes())
    models=[r for r in catalog if r["kind"]=="model"]
    citations=defaultdict(list)
    for model in models:
        for source in model["sources"]:
            url=urldefrag(source["url"]).url
            assert urlsplit(url).scheme in ("https","http") and not urlsplit(url).username
            citations[url].append(dict(slug=model["slug"],title=source["title"],version=source["version"]))
    hosts=defaultdict(list)
    for url in sorted(citations):
        hosts[urlsplit(url).hostname].append(url)
    def group(pair):
        host,urls=pair
        rows=[]
        with requests.Session() as client:
            client.headers["User-Agent"]="llm-from-zero source link verification/1.0"
            for url in urls:
                key=sha256(url.encode()).hexdigest()
                cached=(cache/(key+".json")).exists()
                row=probe(client,url,cache)
                entry=dict(**row,citations=citations[url])
                if row["outcome"]=="html_prefix_without_title":
                    cached=cached and (cache/(key+"-title.json")).is_file()
                    entry["title_check"]=probe(client,url,cache,limit=393216,tag="-title")
                rows.append(entry)
                if not cached:
                    time.sleep(3 if host=="arxiv.org" else .45)
        print(host,len(rows),dict(Counter(r["outcome"] for r in rows)),flush=True)
        return rows
    with ThreadPoolExecutor(max_workers=7) as pool:
        records=[r for batch in pool.map(group,sorted(hosts.items(),key=lambda x:-len(x[1]))) for r in batch]
    records.sort(key=lambda r:r["url"])
    return dict(catalog_sha256=sha256(CATALOG.read_bytes()).hexdigest(),model_pages=len(models),hosts=len(hosts),
                citations=sum(map(len,citations.values())),urls=len(records),outcomes=dict(Counter(r["outcome"] for r in records)),
                title_checks=dict(Counter(r["title_check"]["outcome"] for r in records if "title_check" in r)),
                records=records,scope="HTTP status, public redirect destination and up to 16 KiB per URL; a second request reads until title or 384 KiB if needed. This does not establish factual support, edition, rights or complete reading.")


def verify_rendered(folder, report_file="model-source-links-20261211.json",source_catalog=None, *, report=None):
    catalog=json.loads(CATALOG.read_bytes())
    if report is None:
        report=json.loads((Path(__file__).parent/report_file).read_bytes())
    snapshot=source_catalog if source_catalog is not None else CATALOG.read_bytes()
    assert report["catalog_sha256"]==sha256(snapshot).hexdigest()
    if source_catalog is not None:
        assert [p for p in json.loads(snapshot) if p["kind"]=="model"]==[p for p in catalog if p["kind"]=="model"]
    reachable={r["url"] for r in report["records"] if r.get("status") in (200,206)}
    assert len(reachable)==report["urls"]
    def anchors(slug):
        html=(folder/"zh-cn"/(slug+".html")).read_text(encoding="utf8")
        return {unescape(h).rstrip("/") for h in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',html)}
    models=[r for r in catalog if r["kind"]=="model"]
    placements=0
    for page in models:
        rendered=anchors(page["slug"])
        for source in page["sources"]:
            url=source["url"]
            assert urldefrag(url).url in reachable and url.rstrip("/") in rendered,(page["slug"],url)
            placements+=1
    repairs=json.loads((Path(__file__).parent/"model-source-link-repairs-20261211.json").read_bytes())
    targets=[(repairs["mistral"]["new"],["models/codestral-embed","papers/codestral-embed"]),
             (repairs["minimax"]["tree_url"],["models/minimax-m3","papers/minimax-msa","labs/sparse-blocks"])]
    broken={r["url"] for r in repairs["broken"]}
    for url,pages in targets:
        for page in pages:
            rendered=anchors(page)
            assert url in rendered and not rendered.intersection(broken),page
    return dict(model_pages=len(models),placements=placements,public_urls=len(reachable),repaired_pages=5)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache",type=Path,help="New snapshot directory for a new round; an existing directory resumes the same round.")
    parser.add_argument("output",type=Path)
    parser.add_argument("--browser-cli",help="Path to the installed Playwright CLI for checking client-rendered article headings.")
    parser.add_argument("--browser-report",type=Path)
    args=parser.parse_args()
    if bool(args.browser_cli)!=bool(args.browser_report):
        parser.error("Supply both --browser-cli and --browser-report for the browser check.")
    report=check(args.cache)
    args.output.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    if args.browser_cli:
        template=Path(__file__).with_name("model-source-browser.js")
        urls=[r["url"] for r in report["records"] if r.get("title_check",{}).get("outcome")=="html_prefix_without_title"]
        script=args.cache/"check-article-headings.js"
        script.write_text(template.read_text(encoding="utf8").replace("__URLS__",json.dumps(urls)),encoding="utf8")
        browser=import_module("kimi-sparse").exercise(args.browser_cli,script.resolve())
        browser["script_sha256"]=sha256(template.read_bytes()).hexdigest()
        args.browser_report.write_bytes((json.dumps(browser,ensure_ascii=False,indent=2)+"\n").encode())
    print(report["model_pages"],report["citations"],report["urls"],report["outcomes"])
