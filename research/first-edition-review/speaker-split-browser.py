"""Exercise both lesson routes, compare individual frames to freshly extracted Python results."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

LAB = "labs/document-splits"
MATH = "course/03-math-ml/data-splits-and-generalization"
AUDIO = "course/16-multimodal/audio-inputs"
WIDGET = HERE/"speaker-split-browser.js"
LIBRARY = HERE/"topic-project-library.js"
SEARCH = HERE/"han-titles.js"
ZIP = read(HERE/"speaker-split-python3.13.7.json")
CHART = ROOT/"docs/.vitepress/theme/data/speaker-splits.json"
EXAMPLE = read(CHART)


def unpack(path):
    assert digest(path)==ZIP["archive"] and digest(CHART)==ZIP["chart"]
    with TemporaryDirectory(dir=ROOT/"tmp") as dest:
        with ZipFile(path) as z:
            assert z.testzip() is None and sorted(z.namelist())==sorted(ZIP["members"])
            z.extractall(dest)
        for name,h in ZIP["members"].items():
            assert digest(Path(dest)/name)==h
        runs = {}
        for seed,option in ((1337,[]),(0,["--seed","0"])):
            output = subprocess.check_output([sys.executable,"-I","-B","-X","utf8","speaker_split.py",*option],
                                             cwd=Path(dest)/"speaker-split",timeout=20)
            trial = json.loads(output)
            assert trial.pop("source")=="example" and trial==EXAMPLE["runs"][str(seed)]
            runs[seed] = trial
        return runs


def verify_state(s,width,seed,grouped,runs):
    assert s["dark"]==(width==320) and min(s["buttons"])>=44
    assert s["checkedColors"]==23 and s["minContrast"]>=4.5,(width,s["minContrast"])
    assert s["palette"]==(["#a0e4d5","#153a34","#ffc69d","#492d1f"] if width==320
                          else ["#195b50","#e3f3ef","#8f3912","#ffefdd"])
    for obs,size in zip(s.pop("sizes"),[16,19,22],strict=True):
        assert obs["extent"]==width and obs["measured"]==f"{size}px" and not obs["overflow"],(width,obs)
    assert s["seed"]==f"种子 {seed}" and s["pressed"]==(["false","true"] if grouped else ["true","false"])
    demo = runs[seed]["by_speaker" if grouped else "by_utterance"]
    valid = demo["validation"]
    people = set()
    mapping = {c["id"]:c for c in EXAMPLE["clips"]}
    assert sorted(t["id"] for t in s["tiles"])==sorted(mapping)
    colors = s["palette"]
    assert len(set(colors))==4
    for t in s.pop("tiles"):
        c = mapping[t["id"]]
        yes = t["id"] in valid["ids"]
        expected = f"第 {c['person']} 人，第 {c['chapter']} 章第 {c['line']} 句，{c['frames']} 帧，"+("验证" if yes else "训练")
        assert t["drawn"] and t["frames"]==c["frames"] and t["label"]==expected
        assert t["text"]==("验" if yes else "训")+f" {c['frames']} 帧" and t["valid"]==yes
        rgb = ["rgb"+str(tuple(bytes.fromhex(h[1:]))) for h in (colors[2:] if yes else colors[:2])]
        assert t["colors"]==rgb,(t,rgb)
        if yes and any(mapping[k]["person"]==c["person"] for k in demo["train"]["ids"]):
            people.add(c["person"])
    first = f"验证集有 {valid['utterances']} 句，来自 {valid['speakers']} 人，共 {valid['frames']} 帧。"
    second = ("、".join(map(str,sorted(people)))+f" 号在训练集里也出现过，涉及 {demo['known_speaker_utterances']} 句验证语音。"
              if people else "验证集中的说话人都没在训练集中出现过。")
    assert s["status"]==[first,second],s
    s.update(frames=valid["frames"],verification_ids=valid["ids"],shared=sorted(people))


def verify(data,work,mode):
    assert not data["errors"],data["errors"]
    assert [r["width"] for r in data["runs"]]==[320,390,1280]
    for visit in data["runs"]:
        width = visit["width"]
        assert visit["file"]==f"{mode}-{width}.zip"
        runs = unpack(work/visit["file"])
        for key,anchor in (("fromMath","new-speaker"),("fromAudio","new-speaker"),("toAudio","same-two-frames")):
            link = visit[key]
            assert link["anchor"]==anchor and link["clientRoute"] and link["visible"] and link["focused"],link
        sequence = [(1337,False),(1337,True),(0,True),(0,False),(1337,False),(1337,False)]
        for i,(s,(seed,grouped)) in enumerate(zip(visit["states"],sequence,strict=True)):
            assert s["index"]==i
            verify_state(s,width,seed,grouped,runs)
        for row,(name,kind) in zip(visit["table"],[("语句","by_utterance"),("说话人","by_speaker")],strict=True):
            d = ZIP["network"][kind]
            v = d["validation"]
            assert row==[name,str(v["utterances"]),str(v["speakers"]),str(d["shared_speakers"]),f"{v['frames']:,}"]


def main(mode,cli,work,port):
    assert mode in ("normal","pages")
    site = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/"
    stamp = work/(mode+"-preview.json")
    preview = read(stamp)
    assert preview["kind"]==mode and preview["deployable"] is False
    hashes = {}
    for slug in (LAB,MATH,AUDIO):
        page = work/mode/"zh-cn"/(slug+".html")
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
    verify(data,work,mode)
    print(mode,"180 clips",flush=True)
    content = LIBRARY.read_text("utf8").replace(":4268/",f":{port}/").replace("course/04-neural-networks/checkpoints-and-resume",LAB)
    content = content.replace("最后一个进程只拿选中的模型","两种分法都先取八成").replace("choose-and-resume","new-speaker")
    lib = exercise(LIBRARY,content.replace("检查点与训练恢复","Lab10"))
    assert len(lib["checks"])==2 and not lib["errors"]
    dialog = work/(mode+"-search")
    dialog.mkdir(exist_ok=True)
    checks = [[r["query"],r["target"].split("/zh-cn/")[1]]
              for r in read(HERE/"speaker-split-search-cases.json")["targets"][-2:]]
    params = dict(root=site,work=dialog.as_posix(),checks=checks)
    result = exercise(SEARCH,SEARCH.read_text("utf8").replace("__CONFIG__",json.dumps(params)))
    assert len(result["cases"])==6 and not result["errors"]
    assert all(r["page"]==r["width"] and r["focused"] and r["visible"] for r in result["cases"])
    shots = [work/name for r in data["runs"] for name in r["images"]]+sorted(dialog.glob("*.png"))
    assert len(shots)==9
    data.update(commit=preview["commit"],local_only=True,stamp=digest(stamp),pages=hashes,port=port,
                states=18,tiles=180,sizes=[16,19,22],archive=ZIP["archive"],library=lib,search=result,
                files={s.name:digest(s) for s in (WIDGET,LIBRARY,SEARCH,Path(__file__))},
                screenshots={s.relative_to(work).as_posix():digest(s) for s in shots})
    write(HERE/f"speaker-split-browser-{mode}.json",data)
    print(mode,len(shots),flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main(sys.argv[1],sys.argv[2],Path(sys.argv[3]),int(sys.argv[4]))
