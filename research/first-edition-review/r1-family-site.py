"""Check the rendered family and paper against source measurements, then navigate the ordinary preview."""
from importlib import import_module
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import urlopen

from bs4 import BeautifulSoup

from part17_reader_zip import HERE, ROOT, digest, read, write

BOOK = ROOT/"docs/zh-cn"
MODEL = "models/deepseek-r1"
PAPER = "papers/deepseek-r1"
PREFIX = "http://127.0.0.1:4270/llm-from-zero/zh-cn/"


def tables(html):
    return [[[cell.get_text(strip=True) for cell in tr.select("td")] for tr in table.select("tbody tr")]
            for table in html.select("main .vp-doc table")]


def verify(cli):
    static=import_module("production-links-20261209")
    audit=static.check()
    assert not audit["mismatches"] and not audit["unresolved_body_targets"]
    assert audit["kinds"]["model"]==93 and audit["kinds"]["paper"]==135
    docs={}
    dom={}
    for slug in (MODEL,PAPER):
        path=static.DIST/"zh-cn"/(slug+".html")
        with urlopen(PREFIX+slug,timeout=30) as response:
            assert response.status==200 and response.read()==path.read_bytes()
        dom[slug]=BeautifulSoup(path.read_bytes(),"html.parser")
        assert not dom[slug].select(".katex-error") and dom[slug].select("main .katex")
        docs[slug]=dict(html=digest(path),source=digest(BOOK/(slug+".md")))
    geometry=read(ROOT/"research/reading/r1-distill-geometry-20261210.json")
    sources=read(ROOT/"research/reading/r1-may-tokenizers-20261210.json")
    base_rows,token_rows=tables(dom[MODEL])
    assert len(base_rows)==6
    for name,base,layers,heads in base_rows:
        params=geometry["models"][name.replace(" ","-")]
        assert [base,layers,heads]==[params["base"],str(params["layers"]),f'{params["heads"]} / {params["kv_heads"]}']
    actual=sources["samples"][0]["ids"]
    assert [[int(n) for n in row[1].split("、")] for row in token_rows]==[actual["teacher"],actual["student"]]
    score_rows,=tables(dom[PAPER])
    benchmarks=geometry["paper_tables"]["S4.T6"]
    for row,model in zip(score_rows,("DeepSeek-R1-Zero-Qwen-32B","DeepSeek-R1-Distill-Qwen-32B"),strict=True):
        assert [s.rstrip("%") for s in row[1:]]==benchmarks[model]
    code,=re.findall(r"^~~~python\n(.*?)^~~~",(BOOK/(MODEL+".md")).read_text(encoding="utf8"),re.S|re.M)
    executed=subprocess.check_output([sys.executable,"-B","-I","-S","-X","utf8","-c",code]).decode().strip()
    delta=geometry["base_comparison"]
    assert executed==f'{delta["extra_elements"]} {delta["extra_bytes"]}'
    index=read(HERE/"r1-family-index.json")
    assert index["checker"]==digest(HERE/"split-ties-index.mjs")
    browser=import_module("kimi-sparse").exercise(cli,HERE/"r1-family-reader.js")
    assert [v["width"] for v in browser["widths"]]==[320,390,1280] and not browser["errors"]
    report=dict(docs_tree=subprocess.check_output(["git","rev-parse","HEAD:docs"],cwd=ROOT).decode().strip(),
                catalog=audit["catalog"],pages=audit["page_count"],kinds=audit["kinds"],metadata=audit["checked"],
                body_links=audit["body_local_links"],fragments=audit["local_fragments"],missing=audit["unresolved_body_targets"],
                mismatches=audit["mismatches"],articles=docs,executed_listing=executed,token_rows=token_rows,
                verified_model_rows=len(base_rows),verified_score_rows=len(score_rows),browser=browser,
                queries=index["priorChecks"]+len(index["hits"]),parts=index["parts"],entries=index["asset"]["documents"],
                evidence={p.name:digest(p) for p in (HERE/"r1-family-reader.js",HERE/"r1-distillation-replay.json",
                          ROOT/"research/reading/r1-distill-geometry-20261210.json",ROOT/"research/reading/r1-may-tokenizers-20261210.json")})
    write(HERE/"r1-family-site.json",report)
    print(report["pages"],report["body_links"],report["fragments"],report["queries"],report["parts"],report["entries"])


if __name__=="__main__":
    assert __debug__
    verify(sys.argv[1])
