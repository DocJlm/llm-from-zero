"""Check final axis label line boxes and spacing between adjacent routing results."""
from importlib import import_module
import json
import sys

from part17_reader_zip import ROOT,HERE,write,read,digest

NAME="study-axis"
reader=import_module("study-controls")


def browser(cli,port):
    work=ROOT/"tmp"/NAME
    work.mkdir(exist_ok=True)
    script=work/"run.js"
    template=HERE/(NAME+".js")
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix(),trial=False,styles="")
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),"utf8")
    result=import_module("kimi-sparse").exercise(cli,script)
    assert result["trial"] is False and len(result["report"])==18
    assert not result["errors"]
    result.update(script=digest(template),screenshots={
        f"{name}-{w}-{z}":digest(work/f"{name}-{w}-{z}.png") for name in ("forecast","swap")
        for w in (320,390,1280) for z in (16,22)})
    reader.browser(cli,port,"revised")
    first=read(HERE/"study-controls-ordinary-browser.json")
    final=read(HERE/"study-controls-revised-browser.json")
    for key in first:
        if key not in ("screenshots","returns"):
            assert first[key]==final[key],key
    result["browser"]=digest(HERE/"study-controls-revised-browser.json")
    write(HERE/(NAME+"-reader.json"),result)
    print(len(result["report"]),len(result["screenshots"]),flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if sys.argv[1:]==["bind"]:
        import_module("smol-views").bind(NAME,NAME)
    elif sys.argv[1]=="browser":
        browser(sys.argv[2],int(sys.argv[3]))
    else:
        raise ValueError(sys.argv)
