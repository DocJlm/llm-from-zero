"""Read all affected components' actual variables on both themes."""
from pathlib import Path
import sys
import json
import subprocess
from part17_reader_zip import ROOT,HERE,read,write

BASE="http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal"
PAGES=[["speech-generation-dialogue",".generation-lab","--warm",8],["video-time-evidence",".video-lab","--amber",7]]


def run(theme,phase):
    cmd=["node",sys.argv[1],"-s=palette-"+theme]
    task=ROOT/".references/dark-labs-20261209"/phase/theme
    task.mkdir(exist_ok=True,parents=True)
    opts=dict(root=BASE,theme=theme,pages=PAGES)
    script=task/"check.js"
    script.write_text(Path(__file__).with_suffix(".js").read_text("utf8").replace("__CONFIG__",json.dumps(opts)),"utf8")
    try:
        subprocess.run(cmd+["open",BASE+"/speech-generation-dialogue"],check=True,capture_output=True,timeout=120)
        (task/"start.txt").write_bytes(subprocess.check_output(cmd+["--raw","snapshot"],timeout=60))
        proc=subprocess.run(cmd+["--raw","run-code","--filename",str(script)],capture_output=True,timeout=200)
        (task/"console.log").write_bytes(proc.stdout+b"\n"+proc.stderr)
        if proc.returncode or not proc.stdout.strip().startswith(b"{"):
            raise RuntimeError((proc.stdout+proc.stderr).decode("utf8","replace")[:800])
        data=json.loads(proc.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not data["errors"],data["errors"]
    assert len(data["rows"])==2
    colors=["#d6a660","#dcb273"] if theme=="dark" and phase=="after" else ["#9b651e","#98621d"]
    for row,expected,(_,_,_,count) in zip(data["rows"],colors,PAGES,strict=True):
        assert {r["accent"] for r in row["modes"]}=={expected},row
        assert len({r["mode"] for r in row["modes"]})==count
    return data


if __name__=="__main__":
    assert __debug__
    phase=sys.argv[2]
    assert phase in {"before","after"}
    build=read(HERE/("speech-language-weights-build.json" if phase=="before" else "dark-labs-build.json"))
    assert build["exit"]==0
    rows=[run(theme,phase) for theme in ["light","dark"]]
    for a,b in zip(*[[m for r in t["rows"] for m in r["modes"]] for t in rows],strict=True):
        assert a["mode"]==b["mode"] and ((a["wash"]==b["wash"])==(phase=="before"))
    write(HERE/("dark-labs-"+phase+".json"),dict(build=build["commit"],width=360,rows=rows))
    print(phase,build["commit"],[(t["theme"],[r["modes"][0]["accent"] for r in t["rows"]]) for t in rows])
