"""Audit the actual routes from a family or paper page, without counting global navigation."""
from collections import Counter
from html import unescape
from importlib import import_module
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit
from part17_reader_zip import ROOT, HERE, read, write, digest

prod=import_module("production-links-20261209")


def check():
    index={r["id"]:r for r in read(prod.CATALOG)}
    lookup={prod.BASE+p["link"]:i for i,p in index.items()}
    snapshot=read(HERE/"family-sources-20261209.json")
    prior=read(HERE/"gpt-protocols-links.json")
    assert snapshot["catalog_sha256"]==digest(prod.CATALOG)==prior["catalog"]
    edges={}
    for i,p in index.items():
        if p["kind"]=="navigation":
            continue
        html=(prod.DIST/"zh-cn"/(p["slug"]+".html")).read_text("utf8")
        article=re.search(r'<main\b[^>]*>(.*?)</main>',html,re.S)[1]
        assert "prerequisite-line" not in article and "related-reading" not in article
        url=prod.BASE+p["link"]
        def resolve(href):
            addr=urlsplit(urljoin(url,href))
            if addr.netloc or addr.scheme or not addr.path.startswith(prod.BASE+"/zh-cn/"):
                return None
            path=addr.path.removesuffix(".html")
            dest=lookup.get(path) or lookup.get(path+"/") or lookup.get(path.removesuffix("/index")+"/")
            assert dest,(i,path)
            if dest!=i and index[dest]["kind"]!="navigation":
                return dest
        channels={key:[resolve(href) for href in prod.targets(html,key)] for key in ["prior","related"]}
        channels["main"]=[resolve(unescape(href)) for href in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',article)]
        edges[i]={}
        for channel,targets in channels.items():
            for name in dict.fromkeys(targets):
                if name:
                    edges[i].setdefault(name,[]).append(channel)
    result=[]
    summary={}
    for field,ids in [("lab",snapshot["no_direct_lab"]),("counterpart",snapshot["no_related_counterpart"])]:
        stats=Counter()
        for i in ids:
            kind="lab" if field=="lab" else {"paper":"model","model":"paper"}[index[i]["kind"]]
            direct={j:v for j,v in edges[i].items() if index[j]["kind"]==kind}
            assert all("related" not in v for v in direct.values())
            incoming={j:d[i] for j,d in edges.items() if i in d and index[j]["kind"]==kind}
            via={}
            if not direct:
                for j in edges[i]:
                    targets={k:v for k,v in edges[j].items() if index[k]["kind"]==kind and k!=i}
                    if targets:
                        via[j]=dict(first=edges[i][j],next=targets)
            groups={ch for chans in direct.values() for ch in chans}
            category="+".join(sorted(groups)) or ("two_links" if via else "no_path_within_two")
            stats[category]+=1
            result.append(dict(page=i,need=kind,group=category,direct=direct,incoming=incoming,via=via,
                               code=index[i].get("code")))
        summary[field]=stats
    return dict(build=prior["build"],catalog=prior["catalog"],pages=len(edges),summary=summary,rows=result,
                scope="从生产 HTML 的 main、先修和相关区读取有向站内入口，排除导航页、同页锚点与外站。只对缺 related 项寻找同类目标，单列反向与经一页中转的路径。类别相同不保证主题贴合，未将源码链接当实验页。")


if __name__=="__main__":
    assert __debug__
    out=check()
    baseline=Path(__file__).with_suffix(".json")
    if baseline.exists():
        assert read(baseline)==out,"Different production pages. Keep this baseline and use family-routes-links.py."
    else:
        write(baseline,out)
    print(out["summary"])
    for r in out["rows"]:
        print(r["page"],r["need"],r["group"],list(r["direct"]),list(r["via"])[:3],r["code"])
