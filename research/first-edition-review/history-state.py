"""Check both reader ZIPs and compare the interactive display with the fixed CPU experiments."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import ROOT,HERE,digest,read,write

STEM="history-state"
previous=import_module("nemotron-width")
stage=previous.stage
stage.STEM=STEM
stage.RECEIPT=HERE/(STEM+"-stage.json")


def sources(folder,mode):
    return previous.sources(folder,mode,prior="bc2a54fe8e075ed1a143ef10b6e36fd6e37b6976",stem=STEM,
                            added_ids=("model-deepseek-shared-history","model-qwen-hybrid-state"),inherited=("nemotron-width",))


def command(cwd,args):
    raw=subprocess.check_output([sys.executable,"-I","-S","-B",*args],cwd=cwd)
    return json.loads(raw)


def downloads(work):
    with TemporaryDirectory() as tmp:
        dest=Path(tmp).resolve()
        ds,ds_zip=previous.unpack(work,dest,"shared-history","shared-history")
        path="labs/14-deepseek-mechanisms/shared_history.py"
        baseline=command(ds,[path])
        compare=command(ds,[path,"--unpin","--tokens","1048576"])
        assert baseline["global_bytes"]==2136 and compare["global_bytes"]==933232640
        assert baseline["trace"]["picked"]==[4,1] and compare["trace"]["picked"]==[2,3]
        qwen,qwen_zip=previous.unpack(work,dest,"delta-carry","delta-carry")
        script="labs/24-qwen3/carry_state.py"
        hand=command(qwen,[script])
        assert hand==dict(hand=[2,.5,1.125],carried=[1.125],reset=[1.])
        cache=dest/"cold-inputs"
        args=[script,"--trained","--cache",str(cache)]
        actual=command(qwen,args)
        assert actual["trained"]==read(HERE/"history-state-mechanisms.json")["gate_cases"]["continuation"]
        offline=("import runpy,sys,urllib.request\n"
                 "def offline(*args,**kwargs):\n    raise RuntimeError('unexpected network request')\n"
                 "urllib.request.urlopen=offline\nsys.argv=sys.argv[1:]\nrunpy.run_path(sys.argv[0],run_name='__main__')")
        assert command(qwen,["-c",offline,*args])==actual
        return dict(shared_history=ds_zip,delta_carry=qwen_zip,hand=hand,trained=actual["trained"],offline_replay=True,
                    downloaded_source_files={p.name:digest(p) for p in sorted(cache.iterdir())})


def browser(cli,port,mode):
    work=ROOT/"tmp"/(STEM+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    template=HERE/(STEM+"-reader.js")
    script=work/"run.js"
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix())
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    ui=import_module("kimi-sparse").exercise(cli,script)
    expected=read(HERE/"history-state-mechanisms.json")["block_cases"]
    indexed={(e["visible"],e["budget"]):e for e in expected}
    checked=set()
    for case in ui["cases"]:
        key=(case["visible"],case["budget"])
        checked.add((*key,case["pin"]))
        cpu=indexed[key]["pinned" if case["pin"] else "unpin"]
        assert case["result"]==dict(blocks=cpu["blocks"],slots=cpu["mask_slots"],reachable=cpu["reachable"],picked=cpu["picked"])
    assert len(checked)==len(ui["cases"])==42
    replay=downloads(work)
    for row in ui["layouts"]:
        assert row["values"]==replay["hand"]["hand"] and row["defaults"]["picked"]==[4,1]
    ui.update(template=digest(template),downloads=replay,screenshots={str(w):digest(work/f"blocks-{w}.png") for w in (320,390,1280)})
    write(HERE/(STEM+"-"+mode+"-browser.json"),ui)
    print(mode,len(checked),[(r["width"],r["after"]-r["before"]) for r in ui["layouts"]],flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    action=sys.argv[1]
    if action=="bind":
        previous.base.bind(STEM,STEM)
    elif action=="stage":
        stage.build()
    elif action=="browser":
        browser(sys.argv[2],int(sys.argv[3]),sys.argv[4])
    elif action=="sources":
        print(sources(Path(sys.argv[2]),sys.argv[3]))
    else:
        raise ValueError(action)
