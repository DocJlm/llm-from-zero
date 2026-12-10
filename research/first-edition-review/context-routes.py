"""Find concrete reading paths from course pages, excluding catalog listings and site-wide navigation."""
import argparse
from collections import Counter,deque
from html import unescape
from importlib import import_module
from pathlib import Path
import re
from urllib.parse import unquote,urljoin,urlsplit

from part17_reader_zip import digest,read,write

prod=import_module("production-links-20261209")


def check(dist):
    rows=sorted((r for r in read(prod.CATALOG) if r["kind"]!="navigation"),key=lambda r:(r["order"],r["slug"]))
    by_url={prod.BASE+r["link"]:r["slug"] for r in rows}
    edges={}
    for page in rows:
        url=prod.BASE+page["link"]
        html=(dist/"zh-cn"/(page["slug"]+".html")).read_text(encoding="utf8")
        main=re.search(r"<main\b[^>]*>(.*?)</main>",html,re.S)[1]
        hrefs=[unescape(h) for h in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',main)]
        hrefs+=prod.targets(html,"prior")+prod.targets(html,"related")
        peers=set()
        for href in hrefs:
            dest=urlsplit(urljoin(url,href))
            target=by_url.get(unquote(dest.path).removesuffix(".html"))
            if not dest.netloc and not dest.scheme and target and target!=page["slug"]:
                peers.add(target)
        edges[page["slug"]]=sorted(peers)
    queue=deque(r["slug"] for r in rows if r["kind"]=="course")
    paths={slug:[slug] for slug in queue}
    while queue:
        source=queue.popleft()
        for target in edges[source]:
            if target not in paths:
                paths[target]=paths[source]+[target]
                queue.append(target)
    missing=sorted(set(edges)-paths.keys())
    return dict(catalog_sha256=digest(prod.CATALOG),articles=len(rows),edges=sum(map(len,edges.values())),
                reached=[list(pair) for pair in sorted(Counter(r["kind"] for r in rows if r["slug"] in paths).items())],
                missing=missing,paths={k:paths[k] for k in sorted(paths) if not k.startswith("course/")},
                scope="Shortest article-to-article paths from any course via rendered main, prerequisites and related links; resource articles included, directory and global menus excluded.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist",type=Path)
    parser.add_argument("receipt",type=Path)
    args=parser.parse_args()
    row=check(args.dist)
    write(args.receipt,row)
    print(row["articles"],row["edges"],row["reached"],row["missing"])
