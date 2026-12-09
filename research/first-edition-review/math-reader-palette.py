"""Same exercise and checks across the normal build and the staged Pages build."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

reader=import_module("math-reader-reader")
mode=sys.argv[2]
assert __debug__ and mode in ("before","pages","final")
name="math-reader-"+mode
reader.WORK=reader.WORK/name
reader.OUT=ROOT/"output/playwright"/name
if mode=="pages":
    reader.URL=reader.URL.replace(":4267",":4268")


def palette():
    # Use the previous runner's CLI conventions in independent temporary profiles.
    import json
    import secrets
    import subprocess
    from pathlib import Path
    checks=[]
    for width,theme in [(320,"dark"),(360,"light"),(1280,"light")]:
        work=reader.WORK/str(width)
        work.mkdir(exist_ok=True,parents=True)
        flow=work/"palette.js"
        config=dict(root=reader.URL,width=width,theme=theme)
        flow.write_text(Path(__file__).with_suffix(".js").read_text("utf8").replace("__CONFIG__",json.dumps(config)),"utf8")
        cmd=["node",sys.argv[1],"-s=split-"+secrets.token_hex(4)]
        try:
            subprocess.run(cmd+["open",reader.URL+"/"],check=True,capture_output=True,timeout=90)
            run=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=100)
            if run.returncode or not run.stdout.strip().startswith(b"{"):
                raise RuntimeError((run.stdout+run.stderr).decode("utf8","replace")[:900])
            result=json.loads(run.stdout)
        finally:
            subprocess.run(cmd+["close"],capture_output=True,timeout=60)
        assert not result["errors"] and len(result["palette"])==7
        scores=[s["contrast"] for s in result["palette"]]
        print(width,theme,min(scores),flush=True)
        if mode=="before" and theme=="dark":
            assert scores[0]<4.5
        else:
            assert min(scores)>=4.5
        checks.append(result)
    return checks


if __name__=="__main__":
    report=dict(mode=mode,url=reader.URL,checks=palette())
    if mode!="before":
        reader.OUT.mkdir(exist_ok=True,parents=True)
        report["runs"]=[reader.browser(w,t) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]]
    report["palette_js"]=digest(Path(__file__).with_suffix(".js"))
    report["reader_js"]=digest(reader.SCRIPT)
    write(HERE/(name+".json"),report)
