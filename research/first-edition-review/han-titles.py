"""Search the new index from the actual dialog, preserving the lesson checks."""
from importlib import import_module
import json
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

NAME = "han-titles"
PORT = 4275
book = import_module("span-marks")
stage = book.stage
stage.STEM = book.NAME = NAME
book.PORT = PORT
stage.RECEIPT = book.report("stage")
sources = book.sources
report = book.report
CHECKS = [
    ["标准答案少了一处为什么还能得满分", book.LABEL+"#nested-names"],
    ["三种学习率哪一种先到 2", "course/01-understanding-models/choose-learning-route#rate-comparison"],
    ["两条实验线回答不同的问题", "course/01-understanding-models/choose-learning-route#两条实验线-回答不同的问题"]
]


def ordinary():
    folder = book.previous.NORMAL
    head = read(report("build"))["commit"]
    baseline = read(HERE/"span-marks-build.json")["commit"]
    paths = stage.git("diff","--name-only",baseline,head,"--",*stage.base.INPUTS)
    assert set(paths.splitlines()) == {"docs/.vitepress/search-tokenizer.mjs","tests/chinese-search.test.mjs"}
    sources(folder,"ordinary")
    prod = import_module("production-links-20261209")
    prod.DIST=folder
    result = prod.check()
    result["build"] = head
    assert result == dict(read(HERE/"span-marks-links.json"),build=head)
    write(report("links"),result)
    routes = import_module("context-routes").check(folder)
    assert routes == read(HERE/"span-marks-routes.json")
    write(report("routes"),routes)
    print(result["page_count"],routes["edges"],result["body_local_links"],flush=True)


def browser(cli,port,mode):
    root = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/"
    work = ROOT / "tmp" / f"{NAME}-{mode}-reader"
    work.mkdir(exist_ok=True)
    src = HERE / "han-titles.js"
    dest = work / src.name
    config = dict(root=root,checks=CHECKS,work=work.as_posix())
    dest.write_text(src.read_text("utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    probes = import_module("kimi-sparse").exercise(cli,dest)
    assert not probes["errors"] and len(probes["cases"]) == 3*len(CHECKS), probes["errors"]
    for width in (320,390,1280):
        hits = [r for r in probes["cases"] if r["width"]==width]
        assert [[r["query"],r["target"]] for r in hits] == CHECKS
        assert all(r["visible"] and r["page"]==width and r["focused"] for r in hits)
    probes.update(script=digest(src),commit=read(report("build"))["commit"],
                  images={str(w):digest(work/f"search-{w}.png") for w in (320,390,1280)})
    write(report(mode+"-search"),probes)
    print(mode,"search",len(probes["cases"]),flush=True)
    book.browser(cli,port,mode)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if sys.argv[1:]==["ordinary"]:
        ordinary()
    elif sys.argv[1:]==["stage"]:
        stage.build()
    elif len(sys.argv)==3 and sys.argv[1]=="browser":
        browser(sys.argv[2],PORT,"ordinary")
    elif len(sys.argv)==4 and sys.argv[1]=="width":
        import_module("span-marks-width").verify(sys.argv[2],sys.argv[3])
    else:
        raise ValueError(sys.argv[1:])
