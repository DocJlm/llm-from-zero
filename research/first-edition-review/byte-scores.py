"""Verify byte-counting lessons through the live ordinary build, its code and the upstream scoring receipt."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import re
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest


def verify(cli):
    upstream=read(ROOT/"research/reading/nanochat-cs336-bytes-20261210.json")
    first=upstream["samples"][0]
    assert first["text"]=="书" and first["raw_bytes"]==3 and first["string_roundtrip_bytes"]==6
    assert [e["used"] for e in upstream["base_eval_step_budgets"]]==[0,12,12,24]
    assert len([t for row in upstream["targets"] for t in row if 0<=t<50256])==6
    words=[f"{upstream['uniform_evaluation'][k]['bpb']:.6f}" for k in ["old","new"]]
    routes=["course/05-text-language/perplexity","course/07-first-training/reading-training-results"]
    articles={}
    for slug in routes:
        md=ROOT/"docs/zh-cn"/(slug+".md")
        html=ROOT/"docs/.vitepress/dist/zh-cn"/(slug+".html")
        articles[slug]=dict(source=digest(md),html=digest(html))
    assert all(w in (ROOT/"docs/zh-cn"/(routes[0]+".md")).read_text(encoding="utf8") for w in words)
    ui=import_module("kimi-sparse").exercise(cli,HERE/"byte-scores-reader.js")
    code=ui.pop("code").strip()+"\n"
    assert ui["checked"]==[320,390,1280] and not ui["errors"]
    output=subprocess.check_output([sys.executable,"-B","-I","-S","-X","utf8","-"],
                                   input=code.encode("utf8")).decode("utf8").splitlines()
    assert output==["书 3","e4b9 � 3","a6 � 3"],output
    check=import_module("production-links-20261209").check()
    assert not check["mismatches"] and not check["unresolved_body_targets"]
    searches=read(HERE/"byte-scores-index.json")
    assert searches["checker"]==digest(HERE/"split-ties-index.mjs")
    tests=(ROOT/"tmp/bpb-production-test.log").read_text(encoding="utf-8-sig")
    assert dict(re.findall(r"^# (tests|pass|fail|skipped|cancelled|todo) (\d+)\r?$",tests,re.M))=={
        "tests":"618","pass":"618","fail":"0","cancelled":"0","skipped":"0","todo":"0"}
    write(HERE/"byte-scores.json",dict(articles=articles,site_pages=check["page_count"],
          body_links=check["body_local_links"],fragments=check["local_fragments"],ui=ui,tests=618,
          source=digest(ROOT/"research/reading/nanochat-cs336-bytes-20261210.json"),bpb=words,
          code_sha256=sha256(code.encode()).hexdigest(),output=output,
          search_queries=searches["priorChecks"]+len(searches["hits"]),anchors=searches["hits"][-2:]))
    print(ui,output,words)


if __name__=="__main__":
    assert __debug__
    verify(sys.argv[1])
