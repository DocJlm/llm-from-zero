"""Exercise both reader routes, verify the revised Lab58 commands and replay the 18 Lab59 settings."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,read,digest,write

OLD = import_module("episode-stop-browser")
FRESH = import_module("lab58-version-pack")
SCRIPT = HERE/"lab58-version-browser.js"
PLAN = read(HERE/"lab58-version-python3.12.10.json")
TERMS = read(HERE/"lab58-version-search-cases.json")["targets"][-3:]


def run(mode,cli,work,port):
    assert mode in ("normal","pages")
    base = f"http://127.0.0.1:{port}/llm-from-zero/"
    site = base+"zh-cn/"
    stamp = work/(mode+"-preview.json")
    build = read(stamp)
    assert build["kind"]==mode and not build["deployable"] and not build["uploaded"]
    urls = {}
    for slug in [OLD.GRAD,OLD.LESSON,OLD.STUDY]:
        f = work/mode/"zh-cn"/(slug+".html")
        with urlopen(site+slug,timeout=50) as response:
            assert response.status==200 and response.read()==f.read_bytes()
        urls[slug] = digest(f)

    def exercise(script,config=None,raw=None):
        path = work/(mode+"-"+script.name)
        value = raw if raw else script.read_text("utf8").replace("__CONFIG__",json.dumps(config))
        path.write_text(value,"utf8")
        data = import_module("kimi-sparse").exercise(cli,path)
        write(path.with_suffix(".json"),data)
        return data

    docs = exercise(SCRIPT,dict(mode=mode,site=site,slug=OLD.GRAD,work=work.as_posix()))
    assert not docs["errors"],docs["errors"]
    commands = FRESH.verify()
    assert commands==[r["command"] for r in PLAN["calls"][:4]]
    assert [q["width"] for q in docs["visits"]]==[320,390,1280]
    for row in docs["visits"]:
        assert row["title"]=="先复核自己刚跑出的结果"
        lines = [s.strip() for t in row["blocks"] for s in t.splitlines() if s.strip()]
        assert lines==["python -m pip install -r labs/58-policy-gradient-tree/requirements.txt --index-url https://download.pytorch.org/whl/cpu",*commands],lines
        advice=" ".join(row.pop("advice"))
        for phrase in ("3.12.10","2.8.0+cpu","3.12.14","Software differs from the recorded exact replay","my-run"):
            assert phrase in advice,advice
        for s,px in zip(row["sizes"],[16,19,22],strict=True):
            assert s["width"]==row["width"] and s["font"]==str(px)+"px" and len(s["checks"])==3 and all(c["reached"] for c in s["checks"]),s
    print("Lab58 commands",mode,flush=True)
    local = base+FRESH.ARCHIVE.relative_to(ROOT/"docs/public").as_posix()
    cfg = dict(mode=mode,site=site,work=work.as_posix(),local=local,planned=OLD.PLAN,asset=FRESH.ARCHIVE.as_posix())
    data = exercise(OLD.WIDGET,cfg)
    assert not data["failures"] and [r["width"] for r in data["visits"]]==[320,390,1280],data["failures"]
    assert data["intercepted"]==([OLD.PLAN]*3 if mode=="pages" else [])
    before = read(HERE/f"episode-stop-browser-{mode}.json")
    for visit,prior in zip(data["visits"],before["visits"],strict=True):
        width = visit["width"]
        assert visit["extent"]==width and visit["initial"]==visit["reset"]
        expected_urls = [url.replace("http://127.0.0.1:"+str(before["port"])+"/",base.split("llm-from-zero/")[0])
                         for url in prior["urls"]]
        assert visit["urls"]==expected_urls==[local if mode=="normal" else OLD.PLAN]*2
        for key in ("fromGradient","toStudy","back","table","initial","reset"):
            assert visit[key]==prior[key],key
        samples = visit.pop("cases")
        for case,wanted in zip(samples,OLD.CASES,strict=True):
            OLD.review(case["state"],wanted,width)
            for obs,size in zip(case["sizes"],[16,19,22],strict=True):
                assert obs["size"]==size and obs["measured"]==f"{size}px" and obs["minHeight"]>=44,obs
                assert obs["extent"]==width and not obs["clipped"],obs
        visit["lowestContrast"]=min(v["state"]["contrast"] for v in samples)
        visit["states"]=len(samples)
        path = work/visit["archive"]
        assert digest(path)==PLAN["archive"]
        with ZipFile(path) as z, TemporaryDirectory(dir=ROOT/"tmp") as tmp:
            assert len(z.namelist())==167 and z.testzip() is None
            z.extractall(tmp)
            home = Path(tmp)/FRESH.PACK.NAME
            assert all(line in (home/"START.txt").read_text("utf8").splitlines() for line in commands)
            out = subprocess.check_output([sys.executable,"-I","-B",OLD.PACK.LAB+"episode_stop.py","--all"],cwd=home,timeout=50)
            assert json.loads(out)==OLD.CASES
    print("Lab59 states",mode,flush=True)
    code = OLD.LIBRARY.read_text("utf8").replace(":4268/",f":{port}/").replace("course/04-neural-networks/checkpoints-and-resume",OLD.GRAD)
    code = code.replace("最后一个进程只拿选中的模型","下面三条命令要用同一个 Python").replace("choose-and-resume","check-your-run")
    library = exercise(OLD.LIBRARY,raw=code.replace("检查点与训练恢复","分数怎样产生梯度"))
    assert len(library["checks"])==2 and not library["errors"]
    dialog = work/(mode+"-search")
    dialog.mkdir(exist_ok=True)
    queries = [[t["query"],t["target"].split("/zh-cn/")[1]] for t in reversed(TERMS)]
    search = exercise(OLD.SEARCH,dict(root=site,work=dialog.as_posix(),checks=queries))
    assert len(search["cases"])==9 and not search["errors"]
    assert all(r["page"]==r["width"] and r["focused"] and r["visible"] for r in search["cases"])
    shots = [work/name for r in data["visits"] for name in r["shots"]]+sorted(dialog.glob("*.png"))
    shots += [work/q["file"] for q in docs["visits"]]
    assert len(shots)==12
    sources = [SCRIPT,Path(__file__),Path(OLD.__file__),OLD.WIDGET,OLD.LIBRARY,OLD.SEARCH,Path(FRESH.__file__)]
    data.update(commit=build["commit"],local_only=True,stamp=digest(stamp),port=port,pages=urls,documents=docs,
                archive=PLAN["archive"],release_intercepted=mode=="pages",library=library,search=search,
                states=54,prior_browser=digest(HERE/f"episode-stop-browser-{mode}.json"),
                files={s.name:digest(s) for s in sources},screenshots={s.relative_to(work).as_posix():digest(s) for s in shots})
    write(HERE/f"lab58-version-browser-{mode}.json",data)
    print(mode,len(shots))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]),int(sys.argv[4]))
