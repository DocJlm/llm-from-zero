"""Check the frozen seed evidence against the rendered reader path and its printed Python exercise."""
from importlib import import_module
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

STEM="pythia-release"
previous=import_module("smol-views")
stage=previous.stage
stage.STEM=STEM
stage.RECEIPT=HERE/(STEM+"-stage.json")


def browser(cli,port,mode):
    data=read(ROOT/"research/reading/pythia-release-20261211.json")
    work=ROOT/"tmp"/(STEM+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    template=HERE/(STEM+"-reader.js")
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix())
    script=work/"run.js"
    script.write_text(template.read_text(encoding="utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    result=import_module("kimi-sparse").exercise(cli,script)
    code=result.pop("code")
    assert repr([r["correct"] for r in data["reports"]["rows"]]) in code
    output=subprocess.check_output([sys.executable,"-B","-I","-S","-X","utf8","-"],input=code.encode()).decode().splitlines()
    assert output==["[2590, 2610]","50.46%"] and not result["errors"]
    result.update(code_sha256=sha256(code.encode()).hexdigest(),rendered_output=output,script=digest(template),
                  screenshots={str(r["width"]):digest(work/f"table-{r['width']}.png") for r in result["widths"]})
    write(HERE/(STEM+"-"+mode+"-browser.json"),result)
    print(result["widths"],output,flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run the verification with Python assertions enabled.")
    action=sys.argv[1]
    if action=="bind":
        previous.bind(STEM,STEM)
    elif action=="stage":
        stage.build()
    elif action=="browser":
        browser(sys.argv[2],int(sys.argv[3]),sys.argv[4])
    else:
        raise ValueError(action)
