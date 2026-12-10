"""Recompute the lesson's rendered PyTorch program and check the old-task table in the browser."""
from ast import literal_eval
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys

from part17_reader_zip import HERE,ROOT,digest,write

STEM="teacher-guard"
previous=import_module("smol-views")
stage=previous.stage
stage.STEM=STEM
stage.RECEIPT=HERE/(STEM+"-stage.json")


def browser(cli,port,mode):
    work=ROOT/"tmp"/(STEM+"-"+mode)
    work.mkdir(exist_ok=True)
    template=HERE/(STEM+"-reader.js")
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix())
    script=work/"reader.js"
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    result=import_module("kimi-sparse").exercise(cli,script)
    code=result.pop("code")
    cpu=Path(os.environ.get("BOOK_REVIEW_PYTHON",ROOT/".references/lab-source-replay-20261211/runtime/cpu/Scripts/python.exe"))
    out=subprocess.check_output([cpu,"-B","-I","-X","utf8","-"],input=code.encode()).decode().splitlines()
    assert len(out)==2
    for line,(p,l,g) in zip(out,[(.75,0.,[0.,0.]),(.90,.09233,[.15,-.15])],strict=True):
        first,loss,grad=line.split(" ",2)
        assert float(first)==p and float(loss)==l and literal_eval(grad)==g
    assert not result["errors"] and [r["width"] for r in result["widths"]]==[320,390,1280]
    result.update(script=digest(template),code_sha256=sha256(code.encode()).hexdigest(),rendered_output=out,
                  screenshots={str(r["width"]):digest(work/f"squares-{r['width']}.png") for r in result["widths"]})
    write(HERE/(STEM+"-"+mode+"-browser.json"),result)
    print(out,flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    action=sys.argv[1]
    if action=="bind":
        previous.bind(STEM,STEM)
    elif action=="stage":
        stage.build()
    elif action=="browser":
        browser(sys.argv[2],int(sys.argv[3]),sys.argv[4])
    else:
        raise ValueError(action)
