"""Follow the credit links in a real browser, using the local server at the supplied port."""
import argparse
from importlib import import_module
import json
from pathlib import Path

from part17_reader_zip import ROOT, HERE, digest, read, write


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
    if args.mode!="development":
        names={"gemini","gemini-1-5","gemma-4","kimi-k2","kimi-k3"}
        config["titles"]={r["slug"]:r["title"] for r in read(ROOT/"docs/.vitepress/theme/data/catalog.json")
                          if r["slug"].split("/")[-1] in names}
        links=HERE/"context-routes-reader.js"
        script=work/"route-check.js"
        script.write_text(links.read_text(encoding="utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
        route_check=import_module("kimi-sparse").exercise(args.cli,script)
        assert len(route_check["visits"])==8 and not route_check["errors"]
        row.update(context_routes=route_check["visits"], routes_script=digest(links))
    write(HERE/("site-notices-"+args.mode+"-browser.json"),row)
    print(row["cases"])
