"""Regression for multiple checkbox changes before a render. Keep distinct ordinary builds."""
from importlib import import_module
import json
import sys

from part17_reader_zip import ROOT,HERE,write,read,digest

NAME="chart-switches"
reader=import_module("answer-units")


def check(cli,port,after):
    work=ROOT/"tmp"/NAME
    work.mkdir(exist_ok=True)
    script=work/"run.js"
    template=HERE/(NAME+".js")
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",allPairs=after)
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),"utf8")
    result=import_module("kimi-sparse").exercise(cli,script)
    assert result["allPairs"]==after
    assert [r["width"] for r in result["logs"]]==[320,390,1280]
    for row in result["logs"]:
        assert row["first"]==dict(mask=1,raw="687 / 2,500")
        assert row["individual"]==dict(mask=2,raw="1,374 / 2,500")
        if after:
            assert row["consecutive"]==row["individual"] and row["count"]==1024
        else:
            assert row["consecutive"]==dict(mask=3,raw="2,061 / 2,500") and row["count"]==0
    stem=NAME if after else "answer-units"
    result.update(script=digest(template),build=digest(HERE/(stem+"-build.json")))
    write(HERE/(NAME+("-after.json" if after else "-before.json")),result)
    print(result["logs"][0],flush=True)
    if after:
        reader.browser(cli,port,"revised")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if sys.argv[1:]==["bind"]:
        import_module("smol-views").bind(NAME,NAME)
    elif sys.argv[1] in ("before","after"):
        check(sys.argv[2],int(sys.argv[3]),sys.argv[1]=="after")
    else:
        raise ValueError(sys.argv)
