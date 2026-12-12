"""Exercise the two linked CPU labs against actual reader downloads."""
from importlib import import_module
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write
import reader_125_135 as trials

STEM = "gate-restart"
SCRIPT = HERE / "gate-restart-reader.js"
PAGES = ["course/04-neural-networks/checkpoints-and-resume", "course/12-training-systems/data-parallel-training",
         "labs/index-pool", "labs/glm-blank-infilling","labs/glm130b-gradient-shrink","labs/chatglm-context-budget"]


def receipt(tag):
    return HERE / f"{STEM}-{tag}.json"


def verify(data):
    assert not data["errors"], data["errors"]
    assert [v["width"] for v in data["visits"]] == [320,390,1280]
    expected=["keep-winner","choose-and-resume","uneven-targets","three-plus-one","uneven-targets","uneven-targets"]
    control=read(receipt("cpu"))["runs"][0]
    for visit in data["visits"]:
        assert [r["fragment"] for r in visit["links"]]==expected
        for row in visit["links"]:
            assert all(row[k] for k in ("focused","visible","clientRoute")),row
            assert not row["overflow"] and not row["errors"],row
        assert visit["reset"]=="8"
        assert visit["result"]==dict(visible="6",tail="[4, 5]",selected="[0, 1, 2, 3, 4, 5]"),visit["result"]
        assert visit["selected"]=="7" and len(visit["options"])==8 and "34 个目标" in visit["options"][0]
        assert not visit["gate"]["blocked"] and not visit["pair"]["blocked"], (visit["gate"],visit["pair"])
        assert len(visit["gate"]["cells"])==4 and len(visit["pair"]["math"])==3,visit["pair"]
        for t,row in zip(visit["gate"]["cells"],control["validation"],strict=True):
            assert int(t[0].replace(",",""))==row["step"] and t[1]==format(row["mean_KL"],".6f")
        assert visit["gate"]["source"]==data["visits"][0]["gate"]["source"]
        assert visit["pair"]["source"]==data["visits"][0]["pair"]["source"]


def replay(data,work,mode):
    sample=data["visits"][0]
    reports={}
    with TemporaryDirectory(dir=ROOT/"tmp") as tmp:
        tmp=Path(tmp)
        for name,tag in [("gate-restart","gate"),("glm-windows","pair")]:
            meta=read(receipt("zip")) if tag=="gate" else read(HERE/"glm-windows-bundle.json")
            hashes={k if tag=="gate" else name+"/"+k:v for k,v in meta["members"].items()}
            package=work/(mode+"-"+name+".zip")
            assert digest(package)==meta["sha256"]==digest(ROOT/"docs/public/labs"/name/(name+".zip"))
            with ZipFile(package) as bundle:
                assert sorted(bundle.namelist())==sorted(hashes) and bundle.testzip() is None
                for key,h in hashes.items():
                    dest=tmp/key
                    assert dest.resolve().is_relative_to(tmp.resolve())
                    raw=bundle.read(key)
                    assert sha256(raw).hexdigest()==h
                    dest.parent.mkdir(exist_ok=True,parents=True)
                    with dest.open("xb") as out:
                        out.write(raw)
            commands=[c for block in sample[tag]["source"] for c in block.splitlines() if c.startswith("python -B ")]
            directory=tmp/name
            expected = (["python -B -X utf8 train.py --out continuous",
                         "python -B -X utf8 restart.py start --seed 133 --out first",
                         "python -B -X utf8 restart.py finish --seed 133 --first first --out last",
                         "python -B -X utf8 restart.py check --seed 133 --first first --last last --reference continuous"]
                        if tag=="gate" else
                        ["python -B -X utf8 labs/126-glm-blank-infilling/short_cpu/two_replicas.py --out my-pair.json",
                         "python -B -I -S labs/126-glm-blank-infilling/short_cpu/read_runs.py --pair my-pair.json --window 1"])
            assert commands==expected,(tag,commands)
            if tag=="gate":
                assert digest(directory/"train.py")==digest(ROOT/"labs/133-index-pool/train.py")
                assert digest(directory/"restart.py")==digest(ROOT/"labs/133-index-pool/restart.py")
                runs=[trials.run(directory,cmd) for cmd in commands]
                check=json.loads(runs[-1].stdout)
                assert check["best_step"]==256 and check["post_restart_only"]==768 and check["compared_steps"]==1024
                study=read(directory/"continuous/summary.json")
                saved=read(ROOT/"labs/133-index-pool/training-run-v1/summary.json")
                del study["elapsed_seconds"],saved["elapsed_seconds"]
                assert study==saved
                assert read(directory/"last/record.json")["validation"]==read(directory/"observed.json")["runs"][0]["validation"]
                reports[tag]=dict(archive=digest(package),commands=commands,result=check,
                                  log=digest(directory/"continuous/seed-133/training.jsonl"),
                                  training_updates=study["three_run_training_updates"])
            else:
                env={**trials.ENV,"PYTHONPATH":str(ROOT/"tmp/labs125-135-20261213/numpy235")}
                check=trials.run(directory,["python","-B","-c",
                    "import numpy, torch;print(numpy.__version__,torch.__version__)"],trials.GLOO,env)
                assert check.stdout.decode().strip()=="2.3.5 2.7.1+cpu"
                trials.run(directory,commands[0],trials.GLOO,env)
                row=trials.run(directory,commands[1])
                assert b"19" in row.stdout and b"15" in row.stdout
                h=digest(directory/"my-pair.json")
                assert h==digest(directory/"research/reading/glm-replicas-20261211.json")
                reports[tag]=dict(archive=digest(package),commands=commands,report=h,
                                  first_line=row.stdout.decode().splitlines()[0])
            print(mode,tag,"passed",flush=True)
    return reports


def visit(mode, cli, work, folder, port):
    assert mode in ["normal", "pages"]
    stamp = read(receipt("build"))
    site = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/"
    page_hashes = {}
    for slug in PAGES:
        path = folder / "zh-cn" / (slug + ".html")
        with urlopen(site + slug, timeout=30) as r:
            assert r.read() == path.read_bytes()
        page_hashes[slug] = digest(path)
    cfg = dict(root=site, work=work.as_posix(), mode=mode)
    def ui(script, config):
        fn = work / f"{script.stem}-{mode}.js"
        fn.write_text(script.read_text("utf8").replace("__CONFIG__", json.dumps(config)), encoding="utf8")
        return import_module("kimi-sparse").exercise(cli, fn)
    data = ui(SCRIPT, cfg)
    write(work / f"trace-{mode}.json", data)
    verify(data)
    package = replay(data,work,mode)
    plan = read(receipt("search-cases"))["targets"][-2:]
    searches = [[r["query"], r["target"].removeprefix("/llm-from-zero/zh-cn/")] for r in plan]
    target = work / ("dialog-" + mode)
    target.mkdir(exist_ok=True)
    script = HERE / "han-titles.js"
    result = ui(script, dict(root=site, work=target.as_posix(), checks=searches))
    assert not result["errors"] and len(result["cases"]) == 6
    assert all(r["page"] == r["width"] and r["focused"] and r["visible"] for r in result["cases"])
    screens = [work / name for v in data["visits"] for name in v["shots"]]
    assert len(screens) == 6
    screens += sorted(target.glob("*.png"))
    data.update(commit=stamp["commit"], port=port, pages=page_hashes, package=package, checker=digest(SCRIPT),
                search=result, search_script=digest(script), driver=digest(Path(__file__)),
                screens={p.relative_to(work).as_posix(): digest(p) for p in screens})
    write(receipt("reader-" + mode), data)
    print(mode, len(data["visits"]), package, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    visit(sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]), int(sys.argv[5]))
