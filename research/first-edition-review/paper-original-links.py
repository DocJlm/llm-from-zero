"""Check each paper reader page's primary link, sharing the same round of public response prefixes."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from importlib import import_module
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import urldefrag, urlsplit

import requests

from part17_reader_zip import HERE, digest, read, write

source = import_module("model-source-links")


def rendered(dist, report):
    assert report["catalog_sha256"] == digest(source.CATALOG)
    assert all(r["status"] in (200,206) and r["outcome"] in ("html_title","html_prefix_without_title","pdf_prefix")
               for r in report["records"])
    directory = (dist / "zh-cn/papers/index.html").read_text("utf8")
    entries = re.findall(r'<li\b[^>]*>(.*?)</li>', directory, re.S)
    cards = {}
    for entry in entries:
        target = re.search(r'<a\b[^>]*?href="/llm-from-zero/zh-cn/(papers/[^"#]+)"', entry)
        link = re.search(r'<small\b[^>]*>原始资料 · <a\b[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', entry, re.S)
        if target and link:
            cards[target[1]] = (unescape(link[1]), unescape(link[2]))
    methods = Counter()
    alternates = []
    for source_entry in report["records"]:
        for page in source_entry["papers"]:
            slug, url = page["slug"], page["link"]
            assert cards[slug] == (url, page["title"]), (slug, cards.get(slug))
            html = (dist / "zh-cn" / (slug + ".html")).read_text("utf8")
            anchors = {unescape(a) for a in re.findall(r'<a\b[^>]*?href="([^"]+)"',html)}
            if url in anchors:
                methods["exact"] += 1
                continue
            choices = []
            arxiv = re.fullmatch(r'https://arxiv\.org/abs/(\d+\.\d+v\d+)', url)
            acl = re.fullmatch(r'https://aclanthology\.org/([\w.-]+)/',url)
            if arxiv:
                choices = ["https://arxiv.org/"+fmt+"/"+arxiv[1] for fmt in ("pdf","html")]
            elif acl:
                choices = ["https://aclanthology.org/"+acl[1]+".pdf"]
            equivalent = sorted(anchors.intersection(choices))
            assert equivalent, (slug, url)
            methods["same_paper_and_version"] += 1
            alternates.append(dict(slug=slug, directory=url, article=equivalent))
    assert sum(methods.values()) == len(cards) == report["pages"]
    return dict(directory_cards=len(cards), article_links=dict(methods), alternate_paths=alternates)


def audit(cache, model_report):
    by_url = defaultdict(list)
    for page in read(source.CATALOG):
        if page["kind"] == "paper":
            url = urldefrag(page["originalUrl"]).url
            assert urlsplit(url).scheme == "https" and not urlsplit(url).username
            by_url[url].append(dict(slug=page["slug"], title=page["originalTitle"], link=page["originalUrl"]))
    known = read(model_report)
    assert known["catalog_sha256"] == digest(source.CATALOG)
    observed = {r["url"]:{k:v for k,v in r.items() if k != "citations"} for r in known["records"] if r["url"] in by_url}
    hosts = defaultdict(list)
    for url in sorted(by_url.keys() - observed.keys()):
        hosts[urlsplit(url).hostname].append(url)
    cache.mkdir(parents=True, exist_ok=True)
    def fetch(group):
        host, urls = group
        records = []
        with requests.Session() as client:
            client.headers["User-Agent"] = "llm-from-zero original paper link check/1.0"
            for url in urls:
                row = source.probe(client, url, cache)
                if row["outcome"] == "html_prefix_without_title":
                    row["title_check"] = source.probe(client, url, cache, limit=393216, tag="-title")
                records.append(row)
                time.sleep(3 if host == "arxiv.org" else .45)
        return records
    shared = len(observed)
    with ThreadPoolExecutor(max_workers=6) as pool:
        for records in pool.map(fetch, hosts.items()):
            observed.update({r["url"]:r for r in records})
    rows = [dict(**observed[url], papers=by_url[url]) for url in sorted(by_url)]
    return dict(catalog_sha256=digest(source.CATALOG), shared_report_sha256=digest(model_report),
                pages=sum(map(len, by_url.values())), urls=len(rows), shared=shared,
                outcomes=dict(Counter(r["outcome"] for r in rows)), records=rows,
                scope="Public response and title where available. A fetch does not establish content identity, support, permission or full reading.")


def article_headings(cli, cache, report):
    fragments = {"papers/hunyuan-hy3":["正式发布 hy3"], "papers/hunyuan-hy4":["发布 hy4 preview"],
                 "papers/seed-scene-audio":["introducing","seed audio 1.0"],
                 "papers/seed-full-duplex":["introducing seed full-duplex"],
                 "papers/seed-adaptive":["seed1.6","技术介绍"]}
    targets = [dict(url=r["url"],slug=p["slug"],fragments=fragments[p["slug"]])
               for r in report["records"] for p in r["papers"] if p["slug"] in fragments]
    assert len(targets) == len(fragments)
    template = HERE / "paper-original-headings.js"
    cache.mkdir(parents=True, exist_ok=True)
    script = (cache / "read-headings.js").resolve()
    script.write_text(template.read_text("utf8").replace("__TARGETS__",json.dumps(targets)),encoding="utf8")
    result = import_module("kimi-sparse").exercise(cli,script)
    result.update(template=digest(template), targets=targets)
    return result


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache",type=Path)
    parser.add_argument("model_report",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--dist", type=Path)
    parser.add_argument("--rendered-report", type=Path)
    parser.add_argument("--browser-cli")
    parser.add_argument("--headings-report",type=Path)
    args=parser.parse_args()
    if args.browser_cli or args.headings_report:
        if not (args.browser_cli and args.headings_report):
            parser.error("Supply the browser CLI and heading report together.")
        result=article_headings(args.browser_cli,args.cache,read(args.output))
        write(args.headings_report,result)
        print(len(result["rows"]), "public pages")
        sys.exit(0)
    if args.dist or args.rendered_report:
        if not (args.dist and args.rendered_report):
            parser.error("Specify the built directory and its report together.")
        result=rendered(args.dist,read(args.output))
        write(args.rendered_report,result)
        print(result["directory_cards"],result["article_links"])
        sys.exit(0)
    result=audit(args.cache,args.model_report)
    write(args.output,result)
    print(result["pages"],result["urls"],result["shared"],result["outcomes"])
