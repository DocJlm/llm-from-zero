"""Compare clean reader URLs and search resources to a reviewed website, with no publishing capability."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import tarfile
from urllib.parse import quote
from urllib.request import Request, urlopen

from site_release import ROOT, CHART, PREFIX, LIMIT, archive_name, checksum, digest, need, public_tag

ORIGIN = "https://docjlm.github.io"


def page_paths():
    rows = json.loads((ROOT/"docs/.vitepress/theme/data/catalog.json").read_bytes())
    plan = {"zh-cn/"+p["slug"]+".html":(p["kind"],p["link"][1:]) for p in rows}
    need(len(plan) == len(rows) == len({url for _,url in plan.values()}), "Ambiguous page URL")
    plan["index.html"] = ("root", "")
    for path in ("sitemap.xml","hashmap.json",CHART):
        plan[path] = ("metadata",path)
    return plan


def routes(package):
    receipt = json.loads((package/"receipt.json").read_bytes())
    site = package/archive_name(receipt["commit"])
    need(digest(site) == receipt["gzip_sha256"],"Different website archive")
    plan, records, start = page_paths(), {}, set()
    with tarfile.open(site, "r:gz") as tf:
        for item in tf:
            name = item.name
            if name not in plan and not name.startswith("assets/"):
                continue
            with tf.extractfile(item) as stream:
                if name == "zh-cn/index.html":
                    raw = stream.read()
                    start = set(re.findall(r'(?:src|href)="/llm-from-zero/(assets/[^"]+)"',raw.decode("utf8")))
                    row = (len(raw),sha256(raw).hexdigest())
                else:
                    row = checksum(stream,LIMIT)
            records[name] = row
            if re.fullmatch(r"assets/chunks/@localSearchIndexroot\.[^/]+\.js",name):
                plan[name] = ("search_index",name)
            if re.fullmatch(r"assets/search/[a-f0-9]{32}\.json",name):
                need(name == "assets/search/"+row[1][:32]+".json","Wrong shard name")
                plan[name] = ("search_part",name)
    need(any(k.endswith(".css") for k in start) and any(k.endswith(".js") for k in start), "No app shell")
    for path in start:
        plan.setdefault(path,("entry_asset",path))
    kinds = Counter(k for k,_ in plan.values())
    need(kinds["search_index"] == 1 and kinds["search_part"] and plan.keys() <= records.keys(),"Missing page or chunk")
    return receipt,{PREFIX+quote(target,safe="/@-._~"):[kind,*records[key]] for key,(kind,target) in plan.items()}


def probe(package, port=None):
    proof, plan = routes(package)
    if port is None:
        public_tag(proof["tag"])
        need(proof["rehearsal"] is False,"Previews have no public address")
        origin = ORIGIN
    else:
        need(0 < port < 65536, "Invalid localhost port")
        origin = "http://127.0.0.1:"+str(port)
    counts, sizes = Counter(),Counter()
    checked = []
    for path,(kind,size,h) in plan.items():
        url = origin+path
        req = Request(url,headers={"Accept-Encoding":"identity","User-Agent":"llm-from-zero-site-review"})
        with urlopen(req, timeout=60) as response:
            need(response.status==200 and response.geturl()==url, "Unexpected redirect or status at "+path)
            if kind in {"root","course","paper","lab","model","resource","navigation"}:
                need(response.headers.get_content_type()=="text/html","HTML type mismatch at "+path)
            got = checksum(response, size)
        need(got==(size,h),"Wrong content at "+path)
        counts[kind]+=1
        sizes[kind]+=size
        checked.append((path,size,h))
    return dict(commit=proof["commit"],tag=proof["tag"],transport=proof["gzip_sha256"],
                origin=origin,checks=len(checked),counts=dict(counts),bytes=dict(sizes),
                paths_sizes_and_sha256=sha256(json.dumps(sorted(checked),separators=(",",":")).encode()).hexdigest(),
                checker=digest(Path(__file__)),online=port is None)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--local-port",type=int)
    group.add_argument("--online",action="store_true",help="Use only after public deployment")
    args = parser.parse_args()
    print(json.dumps(probe(args.package,args.local_port),indent=2))
