"""Compare both versions of the 48 missing-related cases, including embedded ZIPs."""
from importlib import import_module
from pathlib import Path
from html import unescape
from urllib.parse import urlsplit
from collections import Counter
import re
from part17_reader_zip import HERE, ROOT, read, write, digest

prod=import_module("production-links-20261209")
paths=import_module("family-paths-20261209")


def check():
    build=read(HERE/"family-routes-build.json")
    panels=read(HERE/"family-routes-panels.json")
    tests=read(HERE/"family-routes-test.json")
    assert build["commit"]==panels["commit"]==tests["commit"]
    assert build["exit"]==tests["exit"]==tests["fail"]==0
    links=prod.check()
    links["build"]=build["commit"]
    assert not links["sources_empty"] and not links["mismatches"] and not links["unresolved_body_targets"]
    assert links["catalog"]==panels["catalog_sha256"]
    assert links["checked"]["source_entries"]==panels["panel_entries"]==1987
    assert panels["panels"]==links["page_count"]-links["kinds"]["navigation"]==498
    old=read(HERE/"family-paths-20261209.json")
    new=paths.check()
    new["build"]=build["commit"]
    assert old["catalog"]==new["catalog"]==links["catalog"]
    index={p["id"]:p for p in read(prod.CATALOG)}
    archive=read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")
    assert not archive["missing"]
    downloads={r["path"]:r for r in archive["files"]}
    replays=read(HERE/"family-routes-replay.json")
    for r in replays["packages"]:
        assert downloads[r["path"].removeprefix("docs/public/")]["sha256"]==r["sha256"]==digest(ROOT/r["path"])
    changes=[]
    cases=[]
    for before,after in zip(old["rows"],new["rows"],strict=True):
        page=after["page"]
        assert page==before["page"] and after["need"]==before["need"]
        assert set(before["direct"])<=set(after["direct"])
        if before["direct"]!=after["direct"]:
            changes.append(dict(page=page,was=before["direct"],now=after["direct"]))
        slug=index[page]["slug"]
        file=prod.DIST/"zh-cn"/(slug+".html")
        body=re.search(r'<main\b[^>]*>(.*?)</main>',file.read_text("utf8"),re.S)[1]
        packages=[]
        for tag in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',body):
            url=urlsplit(unescape(tag))
            if url.netloc or not url.path.startswith(prod.BASE+"/labs/") or not url.path.endswith(".zip"):
                continue
            name=url.path.removeprefix(prod.BASE+"/")
            assert "zh-cn/"+slug+".html" in downloads[name]["from_pages"]
            packages.append(name)
        if after["need"]=="lab":
            assert after["direct"] or packages,page
        cases.append(dict(page=page,need=after["need"],direct=after["direct"],downloads=packages,
                          prior_type=before["group"],new_type=after["group"]))
    assert len(cases)==48 and len(changes)==12
    assert new["summary"]["lab"]=={"main":19,"two_links":2}
    assert new["summary"]["counterpart"]=={"main+prior":12,"prior":11,"two_links":3,"main":1}
    return dict(build=build["commit"],previous=old["build"],runner=digest(Path(__file__)),
                links=links,summary=new["summary"],changes=changes,cases=cases,
                scope="按原 21 个实验页和 27 个跨栏目缺 related 条目一一比较，共 47 页。只统计正文、先修与相关区。ZIP 与实验文章分列。跨文献缺口不据无关两跳自动判为已解决。")


if __name__=="__main__":
    assert __debug__
    result=check()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["summary"],len(result["changes"]),result["links"]["body_local_links"],result["links"]["local_fragments"])
