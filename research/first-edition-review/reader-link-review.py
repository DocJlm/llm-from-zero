"""Bind the local article links to the two renderings, Git objects and dated anonymous response receipts."""
import csv
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha1
from importlib import import_module
from pathlib import Path
from urllib.parse import urlsplit,unquote

scan=import_module("reader-link-http")
linecheck=import_module("reader-source-lines")
ReadingList=import_module("intro-sources-audit").ReadingList
HERE,ROOT=scan.HERE,scan.ROOT
read,digest=scan.read,scan.digest
RELEASE=scan.OWN+"/releases/download/first-edition-rehearsal/"
REPAIRS={
    "https://github.com/Tencent-Hunyuan/HY-World-2.0/blob/df9988efb87bfc0f4947eb3889411cf957478b06/DOCUMENTATION": "https://github.com/Tencent-Hunyuan/HY-World-2.0/blob/df9988efb87bfc0f4947eb3889411cf957478b06/DOCUMENTATION.md",
    "https://github.com/Tencent-Hunyuan/HY-World-2.0/blob/df9988efb87bfc0f4947eb3889411cf957478b06/README": "https://github.com/Tencent-Hunyuan/HY-World-2.0/blob/df9988efb87bfc0f4947eb3889411cf957478b06/README.md",
    "https://github.com/Tencent-Hunyuan/HY-WorldPlay/blob/1588e1336e842b03b0a7860c654ebd7c46bb065e/README": "https://github.com/Tencent-Hunyuan/HY-WorldPlay/blob/1588e1336e842b03b0a7860c654ebd7c46bb065e/README.md",
    "https://github.com/Tencent-Hunyuan/HunyuanWorld-1.0/blob/57fa9f3a79eae1079c279968cdb9d82c75fa7c86/README": "https://github.com/Tencent-Hunyuan/HunyuanWorld-1.0/blob/57fa9f3a79eae1079c279968cdb9d82c75fa7c86/README.md",
    "https://github.com/Tencent-Hunyuan/HunyuanWorld-Mirror/blob/c61300e47ce06db2f02c8e2551aae68be7ae3a0b/README": "https://github.com/Tencent-Hunyuan/HunyuanWorld-Mirror/blob/c61300e47ce06db2f02c8e2551aae68be7ae3a0b/README.md",
    "https://github.com/Upper9527/DrVideo/blob/986d232133e9717a547905d32198f552ce202b5e/main.py": "https://github.com/shubhampachori12110095/DrVideo/blob/986d232133e9717a547905d32198f552ce202b5e/main.py",
    "https://github.com/Upper9527/DrVideo/tree/986d232133e9717a547905d32198f552ce202b5e": "https://github.com/shubhampachori12110095/DrVideo/tree/986d232133e9717a547905d32198f552ce202b5e",
    "https://huggingface.co/google/gemma3n-slicing-configs/blob/cf93a642430e7e6891ca38537b5c8d8dd9ba5a7e/configs.csv": "https://huggingface.co/datasets/google/gemma3n-slicing-configs/blob/cf93a642430e7e6891ca38537b5c8d8dd9ba5a7e/configs.csv",
    "https://docs.mistral.ai/inference/embeddings/code_embeddings": "https://docs.mistral.ai/inference/embeddings/code-embeddings"
}
OBSERVED_BLOBS={
    "https://github.com/Tencent-Hunyuan/HY-World-2.0/blob/df9988efb87bfc0f4947eb3889411cf957478b06/DOCUMENTATION.md": "fc2039d1a1148fdd1d54486fb5aa84d51fce005c",
    "https://github.com/Tencent-Hunyuan/HY-World-2.0/blob/df9988efb87bfc0f4947eb3889411cf957478b06/README.md": "ee3cc07f484d42a6deb811ba0758ad3c19f135b2",
    "https://github.com/Tencent-Hunyuan/HY-WorldPlay/blob/1588e1336e842b03b0a7860c654ebd7c46bb065e/README.md": "a85047c73fdf3404ca3a924c748d7b8d7cca626d",
    "https://github.com/Tencent-Hunyuan/HunyuanWorld-1.0/blob/57fa9f3a79eae1079c279968cdb9d82c75fa7c86/README.md": "621b28fbcffc7f0935d45d3299c02954c13b1727",
    "https://github.com/Tencent-Hunyuan/HunyuanWorld-Mirror/blob/c61300e47ce06db2f02c8e2551aae68be7ae3a0b/README.md": "d8629050c144f36b54c8d39a124a44f7b3b18f5d"
}


def git(*args,stdin=None):
    return subprocess.check_output(["git",*args],cwd=ROOT,input=stdin)


def blob(data):
    return sha1(f"blob {len(data)}\0".encode()+data).hexdigest()


def placements(refs,moves=None):
    return Counter(((moves or {}).get(url,url),page,frag)
                   for url,items in refs.items() for page,frag in items)


def own_objects(urls,rev,catalog):
    requested=[]
    counts=Counter()
    seen=set()
    edit=set()
    for url in sorted(urls):
        if url==scan.OWN:
            counts["repository"]+=1
            continue
        action,ref,path=unquote(url[len(scan.OWN)+1:]).split("/",2)
        assert action in ("blob","tree","edit") and ".." not in path.split("/")
        if action=="edit":
            assert ref=="main"
            edit.add(path)
            assert len(urls[url])==1 and path=="docs/zh-cn/"+catalog[urls[url][0][0]]["slug"]+".md"
        if ref!="main":
            assert re.fullmatch("[0-9a-f]{40}",ref)
            if ref not in seen:
                git("merge-base","--is-ancestor",ref,rev)
                seen.add(ref)
        requested.append(((rev if ref=="main" else ref)+":"+path,"tree" if action=="tree" else "blob"))
        counts[action]+=1
    assert edit=={"docs/zh-cn/"+p["slug"]+".md" for p in catalog.values() if p["slug"]!="index"}
    data="".join(k+"\n" for k,t in requested).encode()
    results=git("cat-file","--batch-check=%(objecttype) %(objectname)",stdin=data).decode().splitlines()
    for (name,kind),result in zip(requested,results,strict=True):
        assert re.fullmatch(kind+" [a-f0-9]{40}",result),(name,result)
    return dict(addresses=len(urls),placements=sum(map(len,urls.values())),types=counts,
                fixed_revisions=sorted(seen),git_objects=len(results),
                object_map=digest(data+"\n".join(results).encode()),network=False)


def panels(folder,catalog):
    checked={}
    for p in catalog.values():
        html=(folder/"zh-cn"/(p["slug"]+".html")).read_text("utf8")
        lists=re.findall(r'<details class="source-list"[^>]*>.*?</details>',html,re.S)
        if p["kind"]=="navigation":
            assert not lists
            continue
        assert len(lists)==1 and p["sources"]
        panel=ReadingList()
        panel.feed(lists[0])
        for src,row in zip(p["sources"],panel.rows,strict=True):
            host=urlsplit(src["url"]).hostname+(" · HTTP" if src["url"].startswith("http:") else "")
            assert row==dict(host=host,title=src["title"].strip(),url=src["url"],
                             version=str(src["version"]).removesuffix("T00:00:00.000Z").strip()),(p["id"],row)
        checked[p["id"]]=panel.rows
    return dict(panels=len(checked),entries=sum(map(len,checked.values())),
                sha256=digest(json.dumps(checked,sort_keys=True).encode()))


def history(files):
    log=defaultdict(list)
    for path in files:
        for line in path.read_text("utf8").splitlines():
            event=json.loads(line)
            url=event.pop("url")
            assert scan.public(url) and not scan.own(url)
            for endpoint in [u for _,u in event.get("redirects",[])]+[event.get("final",url.split("?")[0])]:
                assert scan.public(endpoint) and "?" not in endpoint and "#" not in endpoint
            log[url].append(event)
    for items in log.values():
        items.sort(key=lambda r:datetime.fromisoformat(r["time"]))
    return log


def primary(cache):
    files=[f for version in ("history","primary")
           for f in read(ROOT/("research/manifests/hunyuan-world-"+version+"-v1.json"))["files"]]
    by_url={x["url"]:x for x in files if x.get("url")}
    for url,sha in OBSERVED_BLOBS.items():
        info=by_url[linecheck.raw(url)]
        data=(ROOT/info["path"]).read_bytes()
        assert sha==info["git_blob"]==blob(data) and digest(data)==info["sha256"]
    original=ROOT/".references/multimodal-video/drvideo-primary-v1"
    old,new=read(original/"commit.json"),read(cache/"meta.json")
    commit=new["sha"]
    assert commit==old["sha"]=="986d232133e9717a547905d32198f552ce202b5e"
    assert old["commit"]["tree"]["sha"]==new["tree"]["sha"]
    def entries(path):
        tree=read(path)
        assert tree["sha"]==commit and not tree["truncated"]
        result={r["path"]:[r["mode"],r["type"],r["sha"]] for r in tree["tree"]}
        assert len(result)==len(tree["tree"])
        return result
    table=entries(original/"tree.json")
    assert table==entries(cache/"tree.json")
    main=(original/"source/main.py").read_bytes()
    assert table["main.py"][2]==blob(main)=="6a9f46e7158824c00396d682fef3f347a5153291"
    csvfile=cache/"configs.csv"
    assert csvfile.read_bytes()==(ROOT/".references/google-primary/gemma3n/slicing/configs.csv").read_bytes()
    with csvfile.open(encoding="utf-8-sig",newline="") as stream:
        rows={x["name"]:x for x in csv.DictReader(stream)}
    e2b=rows["Config for official E2B Model"]
    removed=json.loads(e2b["Layers Skipped"])
    assert removed==list(range(20,25))
    assert int(rows["Main model"]["# Layers"])-len(removed)==int(e2b["# Layers"])==30
    return dict(hunyuan_git=OBSERVED_BLOBS,drvideo=dict(commit=commit,tree=new["tree"]["sha"],
                recursive=len(table),blobs=sum(row[1]=="blob" for row in table.values()),
                entries_sha256=digest(json.dumps(table,sort_keys=True).encode()),main_py=digest(main)),
                gemma3n=dict(csv_sha256=digest(csvfile.read_bytes()),skipped=removed,main=35,e2b=30))


def evidence(cache,before,after,work):
    first=list(cache.glob("*.jsonl"))
    later=[cache/(tag+".log") for tag in ("revisit-a","revisit-b","revisit-c","direct-standalone")]
    log=history(first)
    assert sorted(log)==sorted(u for u in before if not scan.own(u))==read(cache/"run.json")["urls"]
    previous=Counter(a[-1]["outcome"] for a in log.values())
    assert {k for k,a in log.items() if a[-1]["outcome"] in ("http_404","http_401")}==REPAIRS.keys()
    assert all(any(a["outcome"]=="rate_limit" for a in attempts[:-1]) for attempts in log.values() if len(attempts)>1)
    attempts=history(first+later)
    public={url:sorted(rows) for url,rows in after.items() if not scan.own(url)}
    assert set(attempts)==set(public)|set(REPAIRS)|{"https://github.com/Upper9527/DrVideo"}
    latest={u:attempts[u][-1] for u in public}
    for old,new in REPAIRS.items():
        assert old not in after and new in public and latest[new]["outcome"]=="html"
        assert latest[new]["status"]==200
    outcomes=Counter(r["outcome"] for r in latest.values())
    doi=read(cache/"doi.json")
    challenges={u for u,r in latest.items() if r["outcome"]=="http_403"}
    assert challenges=={x["URL"] for x in doi.values()}
    for item in doi.values():
        reply=latest[item["URL"]]
        assert item["URL"]=="https://doi.org/"+item["DOI"] and item["title"]
        assert reply["final"]=="https://dl.acm.org/doi/"+item["DOI"] and reply["title"]=="Just a moment..."
    failures=[u for u,r in latest.items() if r["outcome"]=="transport_error"]
    assert len(failures)==5 and all(u.startswith("https://nlp.stanford.edu/IR-book/") and
                                       latest[u]["error"]=="SSLError" for u in failures)
    ok={"html","no_title","pdf","other"}
    assert outcomes.keys()<=ok|{"transport_error","http_403"}
    bounds=linecheck.limits(work)
    line_rows=history([cache/"lines.log"])
    assert line_rows.keys()==bounds.keys()
    for u,intervals in bounds.items():
        last=line_rows[u][-1]
        assert last["status"]==200 and last["bytes"]>0 and max(b for a,b in intervals)<=last["lines"]
    anchors=[(url,frag) for url,refs in public.items() for _,frag in refs if frag]
    filtered=[(url,frag) for url,frag in anchors if url in bounds and linecheck.LINE.fullmatch(frag)]
    cases=[]
    for u,log in sorted(attempts.items()):
        row=dict(url=u,uses=public.get(u,[]),requests=log)
        if u in REPAIRS:
            row.update(retired=sorted(before[u]),replacement=REPAIRS[u])
        if u in bounds:
            row.update(line_requests=line_rows[u],intervals=sorted(bounds[u]))
        cases.append(row)
    totals=dict(before=previous,after=outcomes,addresses=len(latest),occurrences=sum(map(len,public.values())),
                usable_http=sum(outcomes[k] for k in ok),untitled_by_host=Counter(urlsplit(u).hostname
                for u,r in latest.items() if r["outcome"]=="no_title"),request_count=sum(len(x) for x in attempts.values()),
                originals=len(read(cache/"run.json")["urls"]),original_requests=sum(len(x) for x in history(first).values()),
                repair_urls=len(REPAIRS),repair_placements=sum(len(before[u]) for u in REPAIRS),
                hosts=len(set(urlsplit(u).hostname for u in public)),fragments=len(anchors),
                unique_fragments=len(set(anchors)),line_files=len(bounds),line_intervals=sum(map(len,bounds.values())),
                line_placements=len(filtered),other_fragments=len(anchors)-len(filtered))
    return dict(totals=totals,crossref=doi,unconfirmed=sorted(set(failures)|challenges),records=cases)


def review(prior,work,cache):
    manifest=read(cache/"run.json")
    old=read(HERE/"lab58-version-index.json")["localPreview"]
    stage=read(HERE/"reader-links-index.json")["localPreview"]
    catalog=read(scan.CAT)
    slug={r["id"]:r for r in catalog}
    assert len(catalog)==len(slug)==554
    for info,root in [(old,prior),(stage,work)]:
        assert not info["uploaded"] and not info["deployable"]
        for mode in ["normal","pages"]:
            file=root/(mode+"-preview.json")
            assert digest(file.read_bytes())==info[mode] and read(file)["commit"]==info["commit"]
    assert manifest["stamp"]==old["normal"] and manifest["commit"]==old["commit"]
    assert manifest["driver"]==digest((HERE/"reader-link-http.py").read_bytes())
    cat=":docs/.vitepress/theme/data/catalog.json"
    raw=git("show",old["commit"]+cat)
    assert digest(raw)==manifest["catalog"]
    assert git("show",stage["commit"]+cat)==scan.CAT.read_bytes()
    before=scan.links(prior,"normal",json.loads(raw))
    live=scan.links(work,"normal",catalog)
    staged=scan.links(work,"pages",catalog)
    assert placements(before,REPAIRS)==placements(live)
    assert placements(live)==placements({u:v for u,v in staged.items() if not u.startswith(RELEASE)})
    spec=read(ROOT/"scripts/pages-downloads.json")
    zips={RELEASE+Path(r["path"]).name for r in spec["release"]}
    assert set(staged)-set(live)==zips and len(zips)==29
    normal=panels(work/"normal",slug)
    assert normal==panels(work/"pages",slug)
    out=evidence(cache,before,live,work)
    own=own_objects({u:v for u,v in live.items() if scan.own(u)},stage["commit"],slug)
    drivers=[Path(__file__),HERE/"reader-link-http.py",HERE/"reader-source-lines.py",HERE/"intro-sources-audit.py"]
    report=dict(commit=stage["commit"],previous=old["commit"],source=stage,prior_stamp=old["normal"],
                catalog=digest(scan.CAT.read_bytes()),initial=manifest["catalog"],
                scripts={p.name:digest(p.read_bytes()) for p in drivers},sources=normal,own=own,
                rehearsal=dict(additional_urls=len(zips),occurrences=sum(len(staged[k]) for k in zips)),
                primary=primary(cache),**out)
    dest=HERE/"reader-links-evidence.json"
    dest.write_bytes((json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode())
    print(report["totals"],normal,report["rehearsal"],dest.stat().st_size)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    review(*map(Path,sys.argv[1:]))
