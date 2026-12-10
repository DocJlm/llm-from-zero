"""Check the Molmo family, paper, exercise, and a clean replay from the browser download."""
from importlib import import_module
import json
from math import isclose
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT, HERE, read, write, digest


def replay(archive):
    bundle=read(HERE/"card-points-bundle.json")
    assert digest(archive)==bundle["sha256"]
    original=read(ROOT/"research/reading/molmo-grounding-20261210.json")["point_scores"]
    with TemporaryDirectory() as temp:
        with ZipFile(archive) as zipped:
            assert zipped.testzip() is None and set(zipped.namelist())=={"card-points/"+p for p in bundle["members"]}
            zipped.extractall(temp)
        folder=Path(temp)/"card-points"
        assert all(digest(folder/name)==h for name,h in bundle["members"].items())
        lab=folder/"labs/194-card-points"
        cmd=[sys.executable,"-B","-I",str(lab/"score_cards.py")]
        actual=json.loads(subprocess.check_output(cmd,cwd=temp))
        assert actual==read(lab/"results.json")
        for case,v in actual.items():
            for metric in ("precision","recall","f1"):
                assert isclose(v[metric],original[case]["native"][metric],abs_tol=1e-9)
        # Perform the reader's suggested change in this temporary copy.
        scene=read(lab/"scene.json")
        case=next(x for x in scene["cases"] if x["id"]=="repeated")
        assert case["percent"][1]==[29,24]
        case["percent"][1][0]=66
        (lab/"scene.json").write_text(json.dumps(scene),encoding="utf8")
        changed=json.loads(subprocess.check_output(cmd,cwd=temp))
        assert set(changed)==set(actual) and all(actual[k]==changed[k] for k in actual if k!="repeated")
        assert changed["repeated"]==actual["one_each"]
    return dict(sha256=digest(archive),members=len(bundle["members"]),cases=len(actual),
                independent_metric_comparisons=3*len(actual),edited=changed["repeated"])


def verify(cli):
    prod=import_module("production-links-20261209")
    check=prod.check()
    assert check["page_count"]==528 and not check["mismatches"] and not check["unresolved_body_targets"]
    source=ROOT/"labs/194-card-points"
    work=ROOT/"tmp/molmo-reader";work.mkdir(exist_ok=True)
    spec=read(source/"scene.json")
    template=HERE/"molmo-points-reader.js"
    script=work/"show.js"
    script.write_text(template.read_text(encoding="utf8").replace("__CONFIG__",json.dumps(dict(
        work=work.as_posix(),cases=spec["cases"],scores=read(source/"results.json")))),encoding="utf8")
    ui=import_module("kimi-sparse").exercise(cli,script)
    assert [r["width"] for r in ui["checked"]]==[320,390,1280] and all(r["cases"]==8 for r in ui["checked"])
    assert all(ui["images"][scene]==digest(source/(scene+".png")) for scene in ("empty","cards"))
    download=replay(work/"card-points.zip")
    searches=read(HERE/"molmo-points-index.json")
    assert searches["checker"]==digest(HERE/"split-ties-index.mjs")
    tests=(ROOT/"tmp/molmo-production-test.log").read_text(encoding="utf-8-sig")
    build=(ROOT/"tmp/molmo-production-build.log").read_text(encoding="utf-8-sig")
    assert re.search(r"^# pass 618\r?$",tests,re.M) and re.search(r"^# fail 0\r?$",tests,re.M)
    assets=import_module("shelf-edition-assets").audit(prod.DIST,read(prod.CATALOG))
    assert len(assets.pop("pages"))==528
    archives=read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")
    assert archives["archives"]==157 and not archives["missing"]
    headings={"models/molmo-grounding":"three-weights","papers/molmo-pixmo":"why-point-first","labs/card-points":"inspect-three-points"}
    articles={}
    for slug,anchor in headings.items():
        html=prod.DIST/"zh-cn"/(slug+".html")
        assert f'id="{anchor}"' in html.read_text(encoding="utf8")
        articles[slug]=dict(html=digest(html),source=digest(ROOT/"docs/zh-cn"/(slug+".md")))
    report=dict(articles=articles,kind=check["kinds"],body_links=check["body_local_links"],fragments=check["local_fragments"],
                tests=618,build_seconds=float(re.search(r"build complete in ([\d.]+)s",build)[1]),
                chunk_warning="larger than 500" in build,queries=searches["priorChecks"]+len(searches["hits"]),
                search_documents=searches["asset"]["documents"],assets=assets,ui=ui,download=download,
                archives={k:archives[k] for k in ["archives","source_pages","relative_references","markdown_and_license_documents"]},
                source_analysis=digest(ROOT/"research/reading/molmo-grounding-20261210.json"),
                screenshots={str(w):digest(work/f"points-{w}.png") for w in (320,390,1280)})
    write(HERE/"molmo-points.json",report)
    print(check["page_count"],report["body_links"],report["fragments"],report["queries"],report["assets"]["counts"],ui["checked"])


if __name__=="__main__":
    assert __debug__
    verify(sys.argv[1])
