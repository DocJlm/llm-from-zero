"""Check the three rendered lessons, all image choices and the reader's real browser download."""
from importlib import import_module
import json
from pathlib import Path
import sys
import subprocess
from urllib.request import urlopen

from bs4 import BeautifulSoup

from part17_reader_zip import HERE, ROOT, digest, read, write

SLUGS = {"models/claude-vision":"june-chart-score","papers/chartqa":"five-percent-of-what","labs/shelf-chart":"change-one-bar"}
URL = "http://127.0.0.1:4270/llm-from-zero/zh-cn/"


def verify(cli,work):
    work.mkdir(parents=True,exist_ok=True)
    static=import_module("production-links-20261209")
    audit=static.check()
    assert not audit["mismatches"] and not audit["unresolved_body_targets"]
    assert audit["page_count"]==523
    ref=read(ROOT/"labs/192-chart-evidence/results.json")
    articles={}
    for slug,anchor in SLUGS.items():
        file=static.DIST/"zh-cn"/(slug+".html")
        with urlopen(URL+slug,timeout=30) as response:
            assert response.status==200 and response.read()==file.read_bytes()
        soup=BeautifulSoup(file.read_bytes(),"html.parser")
        assert soup.select_one("main #"+anchor) and not soup.select(".katex-error")
        if slug=="labs/shelf-chart":
            rows=soup.select("main .vp-doc table tbody tr")
            assert len(rows)==3
            for row,(rule,values) in zip(rows,ref["totals"].items(),strict=True):
                assert [int(cell.get_text(strip=True)) for cell in row.select("td")[1:]] == [
                    values[name] for name in ("exact","within_five_percent","located","both")]
        articles[slug]=dict(source=digest(ROOT/"docs/zh-cn"/(slug+".md")),html=digest(file))
    template=HERE/"shelf-chart-reader.js"
    script=work/"run.js"
    config=dict(work=work.as_posix(),rows=ref["rows"])
    script.write_text(template.read_text(encoding="utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    ui=import_module("kimi-sparse").exercise(cli,script)
    assert [r["width"] for r in ui["checked"]]==[320,390,1280] and not ui["errors"]
    assert all((r["states"],r["images"])==(60,20) for r in ui["checked"])
    replay=import_module("shelf-chart-replay").verify(work/"shelf-chart.zip")
    assert replay==read(HERE/"shelf-chart-replay.json")
    index=read(HERE/"shelf-chart-index.json")
    assert index["checker"]==digest(HERE/"split-ties-index.mjs")
    report=dict(docs_tree=subprocess.check_output(["git","rev-parse","HEAD:docs"],cwd=ROOT).decode().strip(),
                articles=articles,catalog=audit["catalog"],pages=audit["page_count"],kinds=audit["kinds"],
                body_links=audit["body_local_links"],fragments=audit["local_fragments"],metadata=audit["checked"],
                missing=audit["unresolved_body_targets"],mismatches=audit["mismatches"],browser=ui,
                reader=digest(template),download_sha256=digest(work/"shelf-chart.zip"),
                queries=index["priorChecks"]+len(index["hits"]),parts=index["parts"],entries=index["asset"]["documents"],
                screenshots={str(w):digest(work/f"shelf-{w}.png") for w in (320,390,1280)})
    write(HERE/"shelf-chart-site.json",report)
    print(report["pages"],report["body_links"],report["fragments"],report["queries"],report["parts"],report["entries"])


if __name__=="__main__":
    assert __debug__
    verify(sys.argv[1],(ROOT/"tmp/shelf-chart-browser").resolve())
