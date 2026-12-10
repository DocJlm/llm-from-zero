"""Follow the credit links in a real browser, using the local server at the supplied port."""
import argparse
from importlib import import_module
import json
from pathlib import Path

from part17_reader_zip import ROOT, HERE, digest, write


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli")
    parser.add_argument("port",type=int)
    parser.add_argument("mode",choices=("development","ordinary","staged"))
    args=parser.parse_args()
    work=ROOT/"tmp"/("site-credits-"+args.mode)
    work.mkdir(exist_ok=True)
    template=HERE/"site-notices-reader.js"
    script=work/"run.js"
    config=dict(work=work.as_posix(),base=f"http://127.0.0.1:{args.port}/llm-from-zero/",production=args.mode!="development")
    script.write_text(template.read_text(encoding="utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    row=import_module("kimi-sparse").exercise(args.cli,script)
    assert not row["errors"] and [r["width"] for r in row["cases"]]==[320,1280]
    row.update(script_sha256=digest(template), screenshots={str(w):digest(work/f"credits-{w}.png") for w in (320,1280)})
    write(HERE/("site-notices-"+args.mode+"-browser.json"),row)
    print(row["cases"])
