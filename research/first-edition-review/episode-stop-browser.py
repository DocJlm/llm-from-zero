"""Compare all keyboard states, the lab package, saved page text, and the controlled Gym run."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

PACK = import_module("episode-stop-pack")
WIDGET = HERE/"episode-stop-browser.js"
LIBRARY = HERE/"topic-project-library.js"
SEARCH = HERE/"han-titles.js"
PART = "course/11-reinforcement/"
GRAD = PART+"policy-gradients-from-expectations"
LESSON = PART+"baselines-values-advantages"
STUDY = PART+"evaluating-reasoning-training"
CASES = read(PACK.CHART)
REPLAY = ROOT/"research/manifests/leedl-hw12-20261213-replay.json"
ACTUAL = read(REPLAY)["cases"]
RECEIPT = read(HERE/"episode-stop-python3.13.7.json")
PLAN = "https://github.com/DocJlm/llm-from-zero/releases/download/first-edition-rehearsal/"+PACK.PUBLIC.name


def review(state,ref,width):
    rule = PACK_RULES.index(ref["rule"])
    assert state["pressed"]==[str(i in [ref["cap"]-1,3+rule]).lower() for i in range(6)]
    assert state["input"]==ref["separate"] and state["dark"]==(width==320)
    assert state["contrast"]>=4.5 and state["colorCount"]>=25,(width,state["contrast"])
    assert state["deck"]==([["题号","3 · 6"],["步骤","8 · 2 · 1 · 5"]] if ref["separate"] else [["共用","3 · 8 · 2 · 6 · 1 · 5"]])
    for row,(label,key) in zip(state["rows"],[("采集","collected"),("重放","replay")],strict=True):
        line = ref[key]
        events = line["events"]
        expected = [label,f'第 {line["first"]} 题 · {len(events)} 步',f'{line["score"]} 分']
        assert row["labels"]==expected,(row["labels"],expected)
        for cell,step in zip(row["cells"][:-1],events,strict=True):
            desc = "重复" if step["after_eos"] else "作答" if step["action"]=="answer" else "结束"
            texts = [str(step["draw"]),desc,"+"+str(step["reward"])]
            if step["over_budget"]:
                texts.append("超限")
            assert cell==dict(text=texts,next=False,invalid=step["over_budget"] or step["after_eos"],end=step["step"]==2),cell
        assert row["cells"][-1]==dict(text=[str(line["next_prompt"]),"下题"],next=True,invalid=False,end=False)
    title,text = state["status"]
    expected = ("题号相同" if ref["same_next"] else "题号不同")+f' · 按正确规则应记 {ref["expected_score"]} 分'
    assert title==expected
    extra = ref["collected"]["score"]-ref["replay"]["score"]
    if extra:
        assert f"多记了 {extra} 分" in text
    elif not ref["exact_end"]:
        assert "前缀" in text
    elif not ref["within_budget"]:
        assert "超过了步数上限" in text
    elif rule:
        assert "恰好" in text
    else:
        assert "计入一次" in text


def download(path):
    assert digest(path)==RECEIPT["archive"]
    with TemporaryDirectory(dir=ROOT/"tmp") as tmp:
        with ZipFile(path) as z:
            assert len(z.namelist())==167 and z.testzip() is None
            z.extractall(tmp)
        home = Path(tmp)/PACK.PACK.NAME
        raw = subprocess.check_output([sys.executable,"-B","-I",PACK.LAB+"episode_stop.py","--all"],cwd=home,timeout=45)
        assert json.loads(raw)==CASES


PACK_RULES = ["either","limit","past"]


def main(mode,cli,work,port):
    assert mode in ("normal","pages")
    stamp = work/(mode+"-preview.json")
    build = read(stamp)
    assert build["kind"]==mode and not build["deployable"] and not build["uploaded"]
    base = f"http://127.0.0.1:{port}/llm-from-zero/"
    site = base+"zh-cn/"
    urls = {}
    for slug in [GRAD,LESSON,STUDY]:
        file = work/mode/"zh-cn"/(slug+".html")
        with urlopen(site+slug,timeout=60) as r:
            assert r.status==200 and r.read()==file.read_bytes()
        urls[slug] = digest(file)
    def exercise(path,code):
        target = work/f"{mode}-{path.stem}.js"
        target.write_text(code,encoding="utf8")
        result = import_module("kimi-sparse").exercise(cli,target)
        write(work/f"{mode}-{path.stem}.json",result)
        return result
    cfg = dict(mode=mode,site=site,work=work.as_posix(),local=base+PACK.PUBLIC.relative_to(ROOT/"docs/public").as_posix(),
               planned=PLAN,asset=PACK.PUBLIC.as_posix())
    data = exercise(WIDGET,WIDGET.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)))
    assert not data["failures"],data["failures"]
    assert data["intercepted"]==([PLAN]*3 if mode=="pages" else [])
    assert [v["width"] for v in data["visits"]]==[320,390,1280]
    for visit in data["visits"]:
        width = visit["width"]
        assert visit["extent"]==width
        assert visit["initial"]==visit["reset"]
        review(visit["initial"],CASES[8],width)
        assert [visit[key]["id"] for key in ("fromGradient","toStudy","back")]==["stop-once","episode-replay","stop-once"]
        for item,ref in zip(visit["cases"],CASES,strict=True):
            review(item["state"],ref,width)
            for obs,size in zip(item["sizes"],[16,19,22],strict=True):
                assert obs["size"]==size and obs["measured"]==str(size)+"px" and obs["minHeight"]>=44,obs
                assert obs["extent"]==width and not obs["clipped"],(width,obs)
        visit["lowestContrast"] = min(i["state"]["contrast"] for i in visit["cases"])
        visit["results"] = [[r["state"]["status"][0],*(row["labels"][-1] for row in r["state"]["rows"])] for r in visit.pop("cases")]
        for row,trial in zip(visit["table"],ACTUAL[3:5],strict=True):
            collected = trial["collected"]
            fmt = lambda x:format(x,",.2f").replace("-","−")
            assert row[1:]==[str(collected["rows"][0]["length"]),fmt(collected["mean"]),fmt(trial["replayed"]["mean"])],row
        assert visit["archive"]==f"{mode}-{width}.zip"
        download(work/visit["archive"])
    print(mode,"54 states and 3 archives",flush=True)
    code = LIBRARY.read_text("utf8").replace(":4268/",f":{port}/").replace("course/04-neural-networks/checkpoints-and-resume",LESSON)
    code = code.replace("最后一个进程只拿选中的模型","默认情况下，从 3 号题开始").replace("choose-and-resume","stop-once")
    library = exercise(LIBRARY,code.replace("检查点与训练恢复","这次比平常好多少"))
    assert len(library["checks"])==2 and not library["errors"]
    dialog = work/(mode+"-search")
    dialog.mkdir(exist_ok=True)
    pairs = [[row["query"],row["target"].split("/zh-cn/")[1]] for row in read(HERE/"episode-stop-search-cases.json")["targets"][-2:]]
    params = dict(root=site,work=dialog.as_posix(),checks=pairs)
    search = exercise(SEARCH,SEARCH.read_text("utf8").replace("__CONFIG__",json.dumps(params)))
    assert len(search["cases"])==6 and not search["errors"]
    assert all(r["page"]==r["width"] and r["focused"] and r["visible"] for r in search["cases"])
    shots = [work/name for r in data["visits"] for name in r["shots"]]+sorted(dialog.glob("*.png"))
    assert len(shots)==9
    data.update(commit=build["commit"],local_only=True,stamp=digest(stamp),port=port,pages=urls,
                archive=RECEIPT["archive"],release_intercepted=mode=="pages",library=library,search=search,
                states=54,sizes=[16,19,22],gym=digest(REPLAY),chart=digest(PACK.CHART),
                files={f.name:digest(f) for f in (WIDGET,LIBRARY,SEARCH,Path(__file__))},
                screenshots={f.relative_to(work).as_posix():digest(f) for f in shots})
    write(HERE/f"episode-stop-browser-{mode}.json",data)
    print(mode,len(shots))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main(sys.argv[1],sys.argv[2],Path(sys.argv[3]),int(sys.argv[4]))
