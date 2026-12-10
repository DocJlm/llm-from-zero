"""Verify the ordinary build and the downloadable two-process and timeline experiments."""
from importlib import import_module
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import urlopen

from bs4 import BeautifulSoup

from part17_reader_zip import HERE,ROOT,digest,read,write

PAPER="papers/ultrascale-pipeline"
LAB="labs/microbatch-reduction"


def verify(cli,cpu):
    static=import_module("production-links-20261209")
    audit=static.check()
    assert audit["page_count"]==525 and not audit["mismatches"] and not audit["unresolved_body_targets"]
    report=read(ROOT/"labs/193-microbatch-reduction/results.json")
    articles={}
    for slug,heading in ((PAPER,"logged-and-backward"),(LAB,"pick-the-denominator")):
        file=static.DIST/"zh-cn"/(slug+".html")
        with urlopen("http://127.0.0.1:4270/llm-from-zero/zh-cn/"+slug,timeout=30) as response:
            assert response.status==200 and response.read()==file.read_bytes()
        dom=BeautifulSoup(file.read_bytes(),"html.parser")
        assert dom.select_one("main #"+heading) and not dom.select(".katex-error")
        if slug==LAB:
            rows=dom.select("main .vp-doc table tbody tr")
            cases=[r for r in report["runs"] if r["mask"]=="partial" and r["schedule"]=="1f1b"]
            for row,ref in zip(rows,cases,strict=True):
                expected=[ref["logged_mean"],ref["backprop_objective"],ref["stages"][0]["gradient"][0][0]]
                assert [c.get_text(strip=True) for c in row.select("td")[1:]]==[f"{v:.6f}" for v in expected]
        articles[slug]=dict(html=digest(file),source=digest(ROOT/"docs/zh-cn"/(slug+".md")))
    work=ROOT/"tmp/microbatch-reader-browser"
    work.mkdir(exist_ok=True)
    template=HERE/"microbatch-reader.js"
    script=work/"run.js"
    script.write_text(template.read_text(encoding="utf8").replace("__CONFIG__",json.dumps(dict(work=work.as_posix(),runs=report["runs"]))),encoding="utf8")
    ui=import_module("kimi-sparse").exercise(cli,script)
    assert not ui["errors"] and [(r["width"],r["states"]) for r in ui["checks"]]==[(320,108),(390,108),(1280,108)]
    replay=import_module("microbatch-replay").verify(work/"microbatch-reduction.zip",work/"training-systems.zip",cpu)
    assert replay==read(HERE/"microbatch-replay.json")
    index=read(HERE/"microbatch-index.json")
    assert index["checker"]==digest(HERE/"split-ties-index.mjs")
    build=(ROOT/"tmp/microbatch-edition-build.log").read_text(encoding="utf-8-sig")
    tests=(ROOT/"tmp/microbatch-edition-test.log").read_text(encoding="utf-8-sig")
    values={k:int(v) for k,v in re.findall(r"^# (tests|pass|fail|skipped|cancelled|todo) (\d+)\r?$",tests,re.M)}
    assert values["tests"]==values["pass"]==618 and sum(values.values())==1236
    def tree(path):
        return subprocess.check_output(["git","rev-parse","HEAD:"+path],cwd=ROOT).decode().strip()
    result=dict(docs_tree=tree("docs"),lab_tree=tree("labs/193-microbatch-reduction"),
                build=dict(seconds=float(re.search(r"build complete in ([\d.]+)s",build)[1]),
                large_chunks_warning="larger than 500" in build,log=digest(ROOT/"tmp/microbatch-edition-build.log")),tests=values,
                articles=articles,counts=audit["kinds"],pages=audit["page_count"],body_links=audit["body_local_links"],
                fragments=audit["local_fragments"],mismatches=audit["mismatches"],missing=audit["unresolved_body_targets"],
                queries=index["priorChecks"]+len(index["hits"]),parts=index["parts"],search_entries=index["asset"]["documents"],
                ui=ui,downloads=replay["archives"],replay=digest(HERE/"microbatch-replay.json"),browser_script=digest(template),
                screenshots={str(w):digest(work/f"trace-{w}.png") for w in (320,390,1280)})
    write(HERE/"microbatch-site.json",result)
    print(result["pages"],result["queries"],result["body_links"],result["fragments"])


if __name__=="__main__":
    assert __debug__
    verify(sys.argv[1],Path(sys.argv[2]).resolve(strict=True))
