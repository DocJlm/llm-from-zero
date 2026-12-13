"""Check keyboard use and link visibility in hydrated pages. Playwright CLI, with outside requests disabled."""
from importlib import import_module
from pathlib import Path
import json
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write
from html import unescape
import re

review=import_module("reader-link-review")
cli_check=import_module("kimi-sparse").exercise
script=HERE/"reader-links-browser.js"
targets={
    "models/gemma-3n":"35 − 5 = 30",
    "models/hunyuan-world":"WorldPlay说明",
    "papers/hunyuan-world1":"Director3D",
    "labs/code-file-retrieval":"查询却返回 3072 维",
    "course/16-multimodal/video-time-evidence":"这段代码按字符串键组织上下文",
}


def verify(root,mode,port,cli):
    assert mode in ("normal","pages")
    base=f"http://127.0.0.1:{port}/llm-from-zero/"
    stamp=root/(mode+"-preview.json")
    preview=read(stamp)
    assert mode==preview["kind"] and not preview["uploaded"] and not preview["deployable"]
    catalog={r["slug"]:r for r in read(review.scan.CAT)}
    cases=[]
    pages={}
    for slug,phrase in targets.items():
        page=root/mode/"zh-cn"/(slug+".html")
        pages[slug]=digest(page)
        urls=[unescape(u) for u in re.findall(r'<a\b[^>]*?\shref="([^"]+)"',page.read_text("utf8"))
              if unescape(u) in review.REPAIRS.values()]
        assert urls and len(set(urls))==len(urls)
        cases.append(dict(slug=slug,urls=urls,count=len(catalog[slug]["sources"]),phrase=phrase))
    links=[u for c in cases for u in c["urls"]]
    assert len(links)==10 and set(links)==set(review.REPAIRS.values())
    config=dict(base=base,mode=mode,cases=cases,work=root.resolve().as_posix())
    temp=root/(mode+"-reader-links.js")
    temp.write_text(script.read_text("utf8").replace("__CONFIG__",json.dumps(config,ensure_ascii=False)),"utf8")
    result=cli_check(cli,temp)
    assert not result["failures"] and not result["outbound"],(result["failures"],result["outbound"])
    assert len(result["visits"])==len(targets)*2
    screenshots={}
    for v,(width,case) in zip(result["visits"],((w,c) for w in (320,1280) for c in cases),strict=True):
        assert v["width"]==width and v["dark"]==(width==320) and v["slug"]==case["slug"]
        assert v["first"] and [link["href"] for link in v["checked"]]==case["urls"]
        assert [s[0] for s in v["sizes"]]==[16,22] and all(s[1]<=width+1 for s in v["sizes"])
        for a in v["checked"]:
            assert a["text"] and a["visible"] and a["focused"] and a["contained"]
            # VitePress body links use noreferrer. SourceList adds the explicit noopener token.
            assert a["target"]=="_blank" and "noreferrer" in a["rel"].split()
            if a["source"]:
                assert "noopener" in a["rel"].split()
        if case["count"]>8:
            assert v["filter"]["hits"]==1 and v["filter"]["href"] in case["urls"]
        name=v["screenshot"]
        assert name==f"{mode}-{v['slug'].split('/')[-1]}-{width}.png"
        screenshots[name]=digest(root/name)
    report=dict(commit=preview["commit"],stamp=digest(stamp),local_only=True,port=port,pages=pages,
                drivers={p.name:digest(p) for p in [script,Path(__file__),HERE/"kimi-sparse.py"]},
                screenshots=screenshots,**result)
    write(HERE/("reader-links-browser-"+mode+".json"),report)
    print(mode,len(screenshots),sum(len(v["checked"]) for v in result["visits"]))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    verify(Path(sys.argv[1]),sys.argv[2],int(sys.argv[3]),sys.argv[4])
