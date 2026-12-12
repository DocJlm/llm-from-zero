"""Compare four end-to-end walks and the settled module checks with both rendered books."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import re
import sys

from part17_reader_zip import HERE, digest, read, write

walk = import_module("course-pass")
resume = import_module("answer-return")
FAMILY = "course-pass-"


def snapshot(folder):
    counts = Counter()
    records = {}
    for p in read(walk.CATALOG):
        path = folder / "zh-cn" / (p["slug"]+".html")
        body = path.read_text("utf8").split("<main",1)[1].split("</main>")[0]
        assert 'class="katex-error"' not in body
        math = body.count('class="katex"')
        display = body.count('class="katex-display"')
        assert math >= display
        formulas = re.findall(r'<annotation encoding="application/x-tex">([\s\S]*?)</annotation>',body)
        assert len(formulas) == math, (path,len(formulas),math)
        counts.update(pages=1,math=math,display=display)
        records[p["id"]] = dict(math=math,display=display,sources=sha256(json.dumps(formulas).encode()).hexdigest())
    return dict(totals=dict(counts),records=records)


def inspect(stage):
    archive = HERE / "parallel-pairs-stage.json"
    stamp = read(archive)
    head = stamp["commit"]
    assert not stamp["uploaded"] and stamp["manifest_sha256"] == digest(stage/"manifest.json")
    assert stamp["git_objects"] == import_module("joint-evidence-stage").inputs(head)
    assert digest(walk.CATALOG) == read(HERE / "parallel-pairs-code.json")["catalog"]
    ordinary = snapshot(stage.parent/"normal")
    distributed = snapshot(stage/"pages")
    assert ordinary == distributed
    lessons = walk.course()
    keys = {r["order"]:r["id"] for r in lessons}
    inputs = {}

    def verified(tag,mode,driver):
        path = HERE / (FAMILY+tag+".json")
        inputs[tag] = digest(path)
        row = read(path)
        assert row["commit"] == head and row["port"] == {"normal":4313,"pages":4314}[mode]
        assert row["driver"] == digest(HERE/(driver+".py"))
        return row

    passes, readiness, resumes = [], {}, {}
    for mode in ("normal","pages"):
        positions = verified("reading-"+mode,mode,"course-pass-reading")
        assert positions["rules"] == digest(Path(resume.__file__))
        for name in ("answer-return","answer-return-library"):
            assert positions[name]["checker"] == digest(HERE/(name+".js"))
        assert positions["screenshot"] == digest(stage.parent/(FAMILY+"reading-"+mode+".png"))
        cases = positions["answer-return"]["trace"]
        panel = positions["answer-return-library"]["trace"]
        resume.compare(cases,False)
        resume.check_library(panel)
        resumes[mode] = dict(returns=len(cases["cases"]),max_delta=max(r["delta"] for r in cases["cases"]),
                             saved_return=panel["favorite"]["delta"],rapid=len(cases["rapid"]),anchors=len(cases["anchors"]))
        settled = verified("settled-"+mode,mode,"course-pass-settled")
        assert settled["checker"] == digest(HERE/"course-pass-settled.js") and not settled["errors"]
        assert len(settled["checks"]) == 8
        for width, direction in [(360,"next"),(1280,"prev")]:
            chrono = verified(mode+"-"+direction,mode,"course-pass")
            assert not chrono["errors"] and chrono["catalog"] == digest(walk.CATALOG)
            assert chrono["checker"] == digest(walk.JS) and chrono["width"] == width and chrono["direction"] == direction
            assert chrono["end"].endswith("/zh-cn/"+("models/" if direction=="next" else "course/"))
            seq = list(keys)
            assert [s["order"] for s in chrono["steps"]] == (seq if direction=="next" else seq[::-1])
            later = {s["order"]:s for s in settled["checks"] if s["width"]==width and s["direction"]==direction}
            assert set(later) == {1612,1613,1614,1615}
            totals = Counter()
            for s in chrono["steps"]:
                n = s["order"]
                assert s["title"] and not s["failed"] and not s["overflow"]
                assert not s["formulaErrors"] and not s["clipped"]
                expected = ordinary["records"][keys[n]]
                assert all(expected[k] == s[k] for k in ("math","display")),n
                totals.update({k:s[k] for k in ("math","display","images","answers","wide")})
                if n in later:
                    l = later[n]
                    assert l["before"] == l["after"] == [len(l["pics"]),len(l["titles"])]
                    assert not l["overflow"] and not l["mathErrors"] and all(l["loaded"].values())
                    assert all(w>0 and h>0 for _,w,h in l["pics"])
                    assert all(l[k] == s[k] for k in ("math","display"))
                    summary = {k:v for k,v in l.items() if k not in ("width","direction")}
                    assert summary == readiness.setdefault(n,summary)
            passes.append(dict(mode=mode,direction=direction,width=width,pages=len(seq),steps=len(seq)+1,
                               initial=dict(totals)))
    settled_counts = {str(n):d["after"] for n,d in sorted(readiness.items())}
    return dict(commit=head,stage=digest(archive),driver=digest(Path(__file__)),catalog=digest(walk.CATALOG),
                static=ordinary["totals"],formula_map_sha256=sha256(json.dumps(ordinary["records"],sort_keys=True).encode()).hexdigest(),
                walks=passes,resume=resumes,after_ready=settled_counts,inputs=inputs)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    result = inspect(Path(sys.argv[1]).resolve(strict=True))
    write(HERE/(FAMILY+"review.json"),result)
    print(result["static"],result["after_ready"],result["resume"])
