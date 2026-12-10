"""Exercise both staged chapters through local HTTP and compare every observed reader action."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write


def check(cli,folder):
    stage=read(HERE/"shifted-windows-stage.json")
    assert stage["manifest_sha256"]==digest(folder/"manifest.json")
    src=HERE/"shifted-windows-browser.js"
    template=src.read_text(encoding="utf8")
    assert template.count(":4267/")==template.count("tmp/shifted-windows-")==1
    (ROOT/"tmp").mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        script=Path(tmp)/"probe.js"
        script.write_bytes(template.replace(":4267/",":4268/").replace("tmp/shifted-windows-","tmp/staged-shifted-windows-").encode())
        visits=import_module("kimi-sparse").exercise(cli,script)
    prior=read(HERE/"shifted-windows-browser.json")
    assert prior["script"]==digest(src) and prior["result"]==visits
    result=dict(commit=stage["commit"],manifest=stage["manifest_sha256"],ordinary_receipt=digest(HERE/"shifted-windows-browser.json"),
                runs=[dict(width=v["viewport"],settings=len(v["settings"]),positions=len(v["positions"]),download=v["download"])
                      for v in visits["runs"]],every_observed_value_matches=True)
    write(HERE/"shifted-windows-stage-browser.json",result)
    print(result["runs"])


if __name__=="__main__":
    check(sys.argv[1],Path(sys.argv[2]))
