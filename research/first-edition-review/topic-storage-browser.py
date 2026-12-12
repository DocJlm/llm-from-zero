"""Match both topic selection modes to CPU traces and verify the audio example in Chromium."""
from importlib import import_module
import json
from pathlib import Path
import sys
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, digest, read, write

DATA = ROOT/"docs/.vitepress/theme/data"
GRAPH = read(DATA/"topic-checkpoints.json")
STORAGE = read(DATA/"topic-storage.json")
CPU = read(HERE/"topic-storage-cpu.json")
WIDGET = HERE/"topic-storage-browser.js"
LIBRARY = HERE/"topic-project-library.js"
SEARCH = HERE/"han-titles.js"
FOUR = "course/04-neural-networks/"
LESSON = FOUR+"checkpoints-and-resume"
AUDIO = "course/16-multimodal/audio-inputs"
VALID = FOUR+"validation-modes-and-regularization"


def state(sample,step,delayed):
    row = GRAPH[step-1]
    chosen = max(GRAPH[:step],key=lambda r:r["hits"])
    actual = row if delayed else chosen
    diff = STORAGE["trace"][step-1]["changed"] if delayed else 0
    assert sample["step"]==sample["visible"]==step and sample["chosen"]==chosen["step"]
    assert sample["pressed"]==(["false","true"] if delayed else ["true","false"])
    assert sample["rows"][0]=="、".join(row["ids"])
    assert sample["rows"][1].split()==[str(row["hits"]),"/","3",format(row["loss"],".4f")]
    assert sample["rows"][2]==f"第 {chosen['step']} 步"
    if step<48:
        assert sample["rows"][3]==f"第 {step+1} 步 · "+"、".join(GRAPH[step]["ids"])
    else:
        assert sample["rows"][3]=="48 步已走完"
    expected = (f"读回第 {actual['step']} 步的权重，验证答对 {actual['hits']} / 3 题，交叉熵为 {actual['loss']:.4f}。 "
                f"与第 {chosen['step']} 步的副本相比，{diff} / {STORAGE['parameters']} 个参数值有变化。")
    assert sample["output"]==expected,(sample["output"],expected)
    assert abs(sample["percent"]-100*diff/STORAGE["parameters"])<.0001


def verify(data,work,mode):
    assert not data["errors"],data["errors"]
    assert [r["width"] for r in data["runs"]]==[320,390,1280]
    n = 0
    for visit in data["runs"]:
        width = visit["width"]
        state(visit["initial"],17,False)
        state(visit["delayed"],17,True)
        n += 2
        steps = list(range(1,49)) if width==390 else [1,2,4,10,11,13,17,48]
        pairs = [(label,step) for label in ("ref","copy") for step in steps]
        for trial,(label,step) in zip(visit["trials"],pairs,strict=True):
            assert trial["label"]==label
            state(trial,step,label=="ref")
            n += 1
        for entry in ("dimensions","audioSize"):
            for obs,size in zip(visit[entry],[16,19,22],strict=True):
                assert obs["extent"]==width and obs["measured"]==f"{size}px" and not obs["overflow"],(width,entry,obs)
        for key,anchor in (("toAudio","same-two-frames"),("toFourth","change-neighbor")):
            link = visit[key]
            assert link["anchor"]==anchor and link["clientRoute"] and link["visible"] and link["focused"],link
        expected = CPU["padding"]["outputs"][0]["cases"]
        assert visit["table"]==[[k,p,format(expected[tag]["mean"],".4f")] for tag,k,p in (
            ("neither","否","否"),("keys","是","否"),("pool","否","是"),("both","是","是"))]
        assert visit["code"].strip().splitlines()==["python padding_check.py "+" ".join(cmd)
                                                   for cmd in CPU["padding"]["commands"][1:]]
        assert len(visit["files"])==2
        for name in visit["files"]:
            assert name.startswith(mode) and digest(work/name)==CPU["archive"],name
    return n


def main(mode,cli,work,folder,port):
    assert mode in ("normal","pages")
    site = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/"
    hashes = {}
    for slug in (LESSON,VALID,AUDIO):
        page = folder/"zh-cn"/(slug+".html")
        with urlopen(site+slug,timeout=40) as r:
            assert r.status==200 and r.read()==page.read_bytes()
        hashes[slug] = digest(page)
    def exercise(script,code):
        target = work/f"{mode}-{script.stem}.js"
        target.write_text(code,encoding="utf8")
        result = import_module("kimi-sparse").exercise(cli,target)
        write(work/f"{mode}-{script.stem}.json",result)
        return result
    cfg = dict(site=site,mode=mode,work=work.as_posix())
    data = exercise(WIDGET,WIDGET.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)))
    n = verify(data,work,mode)
    print(mode,n,"states",flush=True)
    lib = exercise(LIBRARY,LIBRARY.read_text("utf8").replace(":4268/",f":{port}/"))
    assert len(lib["checks"])==2 and not lib["errors"]
    dialog = work/(mode+"-search")
    dialog.mkdir(exist_ok=True)
    checks = [["两帧单独算",AUDIO+"#same-two-frames"],["留哪一步评测",LESSON+"#choose-and-resume"]]
    params = dict(root=site,work=dialog.as_posix(),checks=checks)
    content = SEARCH.read_text("utf8").replace("main h2,main h3","main h2,main h3,main h4")
    result = exercise(SEARCH,content.replace("__CONFIG__",json.dumps(params)))
    assert len(result["cases"])==6 and not result["errors"]
    assert all(r["page"]==r["width"] and r["focused"] and r["visible"] for r in result["cases"])
    shots = [work/name for r in data["runs"] for name in r["images"]]+sorted(dialog.glob("*.png"))
    assert len(shots)==9
    data.update(commit=read(HERE/"topic-storage-build.json")["commit"],pages=hashes,port=port,states=n,
                archive=CPU["archive"],library=lib,search=result,files={s.name:digest(s) for s in (WIDGET,LIBRARY,SEARCH,Path(__file__))},
                screenshots={s.relative_to(work).as_posix():digest(s) for s in shots})
    write(HERE/f"topic-storage-browser-{mode}.json",data)
    print(mode,n,len(shots),flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main(sys.argv[1],sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]),int(sys.argv[5]))
