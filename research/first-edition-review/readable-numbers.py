"""Production recheck of decimal wrapping, a code label and six inline prompts."""
from importlib import import_module
import json
from pathlib import Path
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

STEM="readable-numbers"


def compare(dist):
    audit=import_module("exercise-entries").audit
    first=read(HERE/"exercise-entries.json")
    current=audit(dist)
    for key in ["categories","without_panels","inline_titles","media_only"]:
        assert current[key]==first[key]
    assert not current["literal_backticks"]
    assert first["content_sha256"]!=current["content_sha256"]
    return current["content_sha256"]


def browser(cli,port):
    work=ROOT/"tmp"/STEM
    work.mkdir(exist_ok=True)
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix(),
                examples=read(ROOT/"labs/77-affine-quantization/scale-cases.json"),
                titles=read(HERE/"exercise-entries.json")["inline_titles"])
    template=HERE/(STEM+".js")
    script=work/"run.js"
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),"utf8")
    report=import_module("kimi-sparse").exercise(cli,script)
    assert len(report["layouts"])==36 and report["marks"]==[320,390,1280]
    names=["thinking"]+["scale-"+str(w)+"-"+str(z) for w in (320,390,1280) for z in (16,22)]
    return dict(**report,script=digest(template),screenshots={n:digest(work/(n+".png")) for n in names})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if sys.argv[1:]==["bind"]:
        import_module("smol-views").bind(STEM,STEM)
    elif sys.argv[1]=="check":
        report=browser(sys.argv[2],int(sys.argv[3]))
        print("reader",len(report["layouts"]),report["inline"],flush=True)
        report["panels"]=compare(Path(sys.argv[4]))
        write(HERE/(STEM+"-reader.json"),report)
        print("disclosure digest",report["panels"])
    else:
        raise ValueError(sys.argv[1:])
