"""Re-check lesson listings, anchors and the built search index without replacing earlier receipts."""
import re
import sys
import runpy
from html import unescape
from importlib import import_module
from pathlib import Path

from part17_reader_zip import ROOT,HERE,digest,read,write

review=import_module("pages-rehearsal-verify")
BOOK=runpy.run_path(str(HERE/"part02-workflow.py"))
DIST=review.deploy.NORMAL


def listings(chapter):
    path=(DIST/"zh-cn/course/02-computer-python"/(chapter+".html")).resolve()
    assert DIST in path.parents
    source=BOOK["fences"](chapter)
    html=path.read_text("utf8").split("<main",1)[1].split("</main>",1)[0]
    blocks=re.findall(r'<pre\b[^>]*>.*?<code\b[^>]*>(.*?)</code>.*?</pre>',html,re.S)
    decoded=[unescape(re.sub(r'<[^>]*>',"",x)).strip() for x in blocks]
    assert len(decoded)==len(source),(chapter,len(decoded),len(source))
    for i,(a,b) in enumerate(zip(decoded,source,strict=True)):
        assert a==b.strip(),(chapter,i,a[:90],b[:90])
    if chapter.startswith("git-"):
        assert "git-versions" in html and "data-copy=" in html
    return dict(source=BOOK["sources"][chapter],html=digest(path),blocks=len(blocks))


def main(merge):
    stem="part02-git-merge" if merge else "part02-git"
    build=read(HERE/(stem+"-build.json"))
    tests=read(HERE/(stem+"-test.json"))
    guard=read(HERE/"part02-book-checks.json")
    actual=read(HERE/"part02-git.json")
    assert tests["commit"]==build["commit"] and tests["exit"]==build["exit"]==tests["skipped"]==tests["fail"]==0
    assert tests["pass"]==579
    assert digest(HERE/"part02-workflow.py")==actual["runner_sha256"]
    assert len(guard["before"]["cases"])==len(guard["after"]["cases"])==21
    assert guard["before"]["missed_faults"]==9 and guard["after"]["missed_faults"]==0
    assert len(actual["cases"])==8
    pages={name:listings(name) for name in ["classes-and-objects","git-and-reading-projects"]}
    assert all(guard["after"]["hashes"][k]==v["source"] for k,v in pages.items())
    assert actual["chapters"]["git-and-reading-projects"]==pages["git-and-reading-projects"]["source"]
    if merge:
        exercise=read(HERE/"part02-git-merge.json")
        assert exercise["chapters"]=={"git-and-reading-projects":pages["git-and-reading-projects"]["source"]}
        assert not exercise["unmerged"] and exercise["commits"]==4
        assert [check["exit"] for check in exercise["checks"]]==[0,0,0,1,0,0]
        pages["count-model-parameters"]=listings("../../labs/count-model-parameters")
    site=review.verify_site(DIST)
    assert site["checks"]["checked"]["source_entries"]==(2011 if merge else 2010)
    ids=review.sections(DIST/"assets/chunks"/site["search"]["name"])
    assert any("git-and-reading-projects#明明改回了原样" in k for k in ids)
    for key in pages:
        pages[key]["search_sections"]=sum(("/"+key+"#") in k for k in ids)
    return dict(commit=build["commit"],checks=site,search_sections=len(ids),pages=pages,
                scope="本次常规构建，独立读取当前成品索引的文档标识及目录。代码块比较忽略两端空白。未检查全部外链、历史分包或线上版本。")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    assert sys.argv[1:] in ([],["--merge"])
    merge=sys.argv[1:]==["--merge"]
    data=main(merge)
    write(HERE/("part02-git-merge-render.json" if merge else "part02-git-render.json"),data)
    print(data["checks"]["checks"]["body_local_links"],data["search_sections"],data["pages"])
