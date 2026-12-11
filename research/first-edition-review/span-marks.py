"""Check section 1403 against the frozen data path and both production versions."""
from importlib import import_module
import json
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

NAME = "span-marks"
LABEL = "course/14-evaluation-reliability/scoring-text-and-code"
UI = ROOT/"docs/.vitepress/theme/components/SpanOverwrite.vue"
PORT = 4274
previous = import_module("record-weights")
stage = previous.stage
stage.STEM = NAME
stage.RECEIPT = HERE / (NAME + "-stage.json")
cases = import_module("span-marks-cases")
TOPICS = ["加上“书店”这个类别，哪两种顺序可以找回两条？","保留单层标签，换一种写入次序就能找回全部 26081 处吗？"]


def report(suffix):
    return HERE / f"{NAME}-{suffix}.json"


def sources(folder, mode):
    base = previous.catalog_review(folder)
    assert base == read(HERE/"heading-return-sources.json")
    fn = import_module("factuality-units-code")
    fn.NAME = NAME
    code = fn.sources(folder)
    old = read(HERE/"heading-return-code.json")
    assert code == dict(old, commit=read(report("build"))["commit"])
    current = import_module("exercise-entries").audit(folder)
    prior = read(HERE/"heading-return-entries.json")
    group = prior["categories"]["course"]
    group["authored"] += 2
    group["questions"] += 2
    assert current["content_sha256"] != prior["content_sha256"]
    assert current == dict(prior,content_sha256=current["content_sha256"])

    text = (folder/"zh-cn"/(LABEL+".html")).read_text("utf8")
    part = text.split('<h3 id="nested-names"',1)[1].split('<h2 ',1)[0]
    assert part.count("span-sheet") >= 1 and all(q in part for q in TOPICS)
    dev = read(cases.OUTPUT)["data"]
    assert all(str(dev[k]) in part for k in ["rows","annotations","nonoverlap_max","forward_matched","reversed_matched","forward_lost"])
    assert str(dev["annotations"]-dev["nonoverlap_max"]) in part
    assert str(dev["nonoverlap_max"]-dev["forward_matched"]) in part
    assert cases.base.COMMIT in part and cases.base.RESULT.with_suffix(".md").name in part
    for name, record in [("entries",current),("sources",base),("code",code)]:
        if mode == "ordinary":
            write(report(name),record)
        else:
            assert record == read(report(name))
    return base


def ordinary():
    folder = previous.NORMAL
    files = stage.git("diff","--name-only","d1d80bb5a",read(report("build"))["commit"],"--","docs","labs")
    assert set(files.splitlines()) == {UI.relative_to(ROOT).as_posix(),"docs/zh-cn/"+LABEL+".md"}
    sources(folder,"ordinary")
    prod = import_module("production-links-20261209")
    prod.DIST = folder
    result = prod.check()
    result["build"] = read(report("build"))["commit"]
    assert result == dict(read(HERE/"heading-return-links.json"),build=result["build"],body_local_links=12942,local_fragments=10072)
    write(report("links"),result)
    routes = import_module("context-routes").check(folder)
    assert routes == read(HERE/"heading-return-routes.json")
    write(report("routes"),routes)
    print(result["page_count"],routes["edges"],result["body_local_links"],flush=True)


def inspect_states(runs):
    reference = read(cases.OUTPUT)["cases"]
    assert [r["width"] for r in runs] == [320,390,1280]
    for row in runs:
        assert row["questions"] == TOPICS
        assert row["hit"] == "/llm-from-zero/zh-cn/"+LABEL+"#nested-names"
        assert row["status"] == [200,True]
        for state, target in zip(row["states"], reference, strict=True):
            assert all(state[key] == value for key,value in target.items()), (row["width"],state,target)
            assert [r["px"] for r in state["sizes"]] == [16,19,22]
            assert all(r["over"]<=1 and r["width"]==row["width"] for r in state["sizes"])


def browser(cli, port, mode):
    root = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn"
    work = ROOT/"tmp"/f"{NAME}-{mode}-reader"
    work.mkdir(exist_ok=True)
    for task in ("browser","positions"):
        main = task == "browser"
        template = HERE/("span-marks.js" if main else "factuality-units-positions.js")
        config = (dict(root=root+"/", work=work.as_posix()) if main else
                  dict(root=root,slugs=[LABEL,"papers/hunyuan-mt1","labs/code-hole","models/codestral"]))
        script = work/template.name
        script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
        result = import_module("kimi-sparse").exercise(cli,script)
        assert not result["errors"], result["errors"]
        result.update(script=digest(template), commit=read(report("build"))["commit"])
        if main:
            inspect_states(result["runs"])
            result["screens"] = {p:digest(work/(p+".png")) for p in
                                 [f"{w}-{n}" for w in [320,390,1280] for n in (2,6)]}
            result.update(cases_sha256=digest(cases.OUTPUT), component_sha256=digest(UI))
            if mode == "staged":
                prior = read(report("ordinary-browser"))
                assert all(result[key]==val for key,val in prior.items() if key!="screens")
            print(mode, "matched",len(result["runs"])*8,flush=True)
        else:
            assert len(result["cases"]) == 8
            if mode == "staged":
                for a,b in zip(read(report("ordinary-positions"))["cases"],result["cases"],strict=True):
                    assert all(a[k]==b[k] for k in ["width","slug","ordinal","excerpt","heading"])
            print(mode,"reading",len(result["cases"]),flush=True)
        write(report(mode+"-"+task),result)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable checks")
    if sys.argv[1:] == ["ordinary"]:
        ordinary()
    elif sys.argv[1:] == ["stage"]:
        stage.build()
    elif sys.argv[1] == "browser" and len(sys.argv) == 3:
        browser(sys.argv[2],PORT,"ordinary")
    else:
        raise ValueError(sys.argv[1:])
