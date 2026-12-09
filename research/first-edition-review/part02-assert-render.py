"""Check the deployed-format code block against the actual lesson used in the interpreter tests."""
from html import unescape
from importlib import import_module
from pathlib import Path
import re
import json
import subprocess
import runpy
from part17_reader_zip import ROOT,HERE,digest,read,write

review=import_module("pages-rehearsal-verify")
dist=review.deploy.NORMAL
chapter="exceptions-and-debugging"
slug="course/02-computer-python/"+chapter
source=ROOT/"docs/zh-cn"/(slug+".md")
page=dist/"zh-cn"/(slug+".html")


def run():
    build=read(HERE/"part02-assert-build.json")
    tests=read(HERE/"part02-assert-test.json")
    guards=read(HERE/"part02-assert-guard.json")
    assert build["commit"]==tests["commit"] and build["exit"]==tests["exit"]==0
    assert tests["fail"]==tests["skipped"]==0 and tests["pass"]==569
    assert len(guards["checks"])==15 and guards["sources"][chapter]==digest(source)
    old=read(HERE/"pages-rehearsal-verify.json")["default"]
    current=review.verify_site(dist)
    assert current["checks"]==old["checks"]
    assert current["extra_sitemap"]==old["extra_sitemap"]
    idx=dist/"assets/chunks"/current["search"]["name"]
    sections=review.sections(idx)
    route="/llm-from-zero/zh-cn/"+slug
    targets=[s for s in sections if s.split("#")[0]==route]
    # Chinese search stores overlapping pairs, not verbatim phrases.
    terms="""import {pathToFileURL} from 'node:url'
    import {tokenizeSearch} from './docs/.vitepress/search-tokenizer.mjs'
    const data=JSON.parse((await import(pathToFileURL(process.argv[1]))).default)
    const words=tokenizeSearch('断言已关闭')
    const index=new Map(data.index)
    const found=Object.keys(data.documentIds).filter(id=>words.every(w=>index.get(w)?.[data.fieldIds.text]?.[id]))
    process.stdout.write(JSON.stringify({words,hits:found.map(id=>data.documentIds[id])}))"""
    matches=json.loads(subprocess.check_output(["node","--input-type=module","-e",terms,str(idx)],cwd=ROOT))
    assert matches["words"]==["断言","言已","已关","关闭"]
    hits=sorted(set(matches["hits"]).intersection(targets))
    assert len(hits)==1 and "没有报错的程序" in hits[0],hits
    html=page.read_text("utf8").split("<main",1)[1].split("</main>",1)[0]
    snippets=[unescape(re.sub(r"<[^>]*>","",x)).strip() for x in re.findall(r'<pre\b[^>]*>.*?<code\b[^>]*>(.*?)</code>.*?</pre>',html,re.S)]
    blocks=runpy.run_path(str(HERE/"part02-workflow.py"))["fences"](chapter)
    assert len(snippets)==len(blocks),(len(snippets),len(blocks))
    for i,(rendered,expected) in enumerate(zip(snippets,blocks,strict=True)):
        assert rendered==expected.strip(),(i,repr(rendered[:130]),repr(expected[:130]))
    assert "去掉" in html and "0.5" in html
    return dict(commit=build["commit"],source_sha256=digest(source),page_sha256=digest(page),
                code_blocks=len(blocks),search_entries=len(sections),lesson_routes=targets,
                optimized_warnings=sum("断言已关闭" in r["error"] for r in guards["checks"]),
                terms=matches["words"],same_section=hits,site=current,
                scope="常规构建。按 HTML 去除高亮标签，解码字符引用，逐段对照源码。核对提示的四个双字词指向同一小节。未据此推断搜索排序，未重跑浏览器或 Release 分包。")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    result=run()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["code_blocks"],result["search_entries"],len(result["lesson_routes"]),result["optimized_warnings"])
