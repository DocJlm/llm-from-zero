"""Verify the new count with the frozen model, the site-wide checks, and the local reader page."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

STEM="output-head-count"
anchors=import_module("reading-position-render")
review=anchors.review


def verify(cli):
    files=[HERE/(STEM+s+".json") for s in ("-build","-test","-index")]
    build,tests,index=map(read,files)
    before=read(HERE/"word-diversity-render.json")
    assert build["commit"]==tests["commit"] and tests["pass"]==618
    assert build["exit"]==tests["exit"]==tests["fail"]==tests["skipped"]==0
    queries=index["priorChecks"]+len(index["hits"])
    assert queries==before["queries"]+2 and index["checker"]==digest(HERE/"split-ties-index.mjs")
    hits=index["hits"][-2:]
    assert [h["q"] for h in hits]==["填进预算表","为什么还能数到输出头"]
    assert all(h["id"].endswith("architecture-budgets#count-output-head") and 1<=h["rank"]<=16 for h in hits)
    site=review.verify_site(anchors.dist)
    assert site["checks"]["checked"]["source_entries"]==before["site"]["checks"]["checked"]["source_entries"]+1
    assert index["asset"]==read(review.SEARCH)["asset"] and all(index["asset"][k]==v for k,v in site["search"].items())
    math=read(review.MATH)
    assert {k:v for k,v in math.items() if k!="files"}==before["math"]
    targets=anchors.verify_index(index["asset"],math,before["targets"]["documents"]+1)
    assert not targets["missing"] and not targets["multiple"]
    assert digest(review.ARCHIVE)==before["evidence"][review.ARCHIVE.relative_to(ROOT).as_posix()]
    source=ROOT/"research/reading/diy-llm-scaling-counts-20261210.py"
    counted=json.loads(subprocess.check_output([sys.executable,"-B","-X","utf8",str(source)]))
    assert counted==read(source.with_suffix(".json"))
    ui=import_module("kimi-sparse").exercise(cli,HERE/(STEM+".js"))
    assert [r["width"] for r in ui["runs"]]==[320,390,1280] and not ui["errors"]
    r=counted["counts"][0]
    parts=r["parts"]
    values=[parts[k] for k in ("token_embeddings","position_embeddings","layers","ln_final","lm_head")]+[r["all_parameters"]]
    assert all(run["values"]==values for run in ui["runs"])
    files.extend([Path(__file__),HERE/(STEM+".js"),HERE/"kimi-sparse.py",HERE/"split-ties-index.mjs",
                  HERE/"search-status-build.py",review.prod.CATALOG,review.SEARCH,review.MATH,review.ARCHIVE,
                  source,source.with_suffix(".json"),source.with_suffix(".md"),
                  ROOT/"docs/zh-cn/course/09-modern-architectures/architecture-budgets.md"])
    return dict(commit=build["commit"],baseline=before["commit"],tests=tests["pass"],queries=queries,hits=hits,
                parts=index["parts"],targets=targets,site=site,math=before["math"],downloads=read(review.ARCHIVE)["archives"],
                browser=ui,evidence={p.relative_to(ROOT).as_posix():digest(p) for p in files})


if __name__=="__main__":
    assert __debug__
    result=verify(sys.argv[1])
    write(HERE/(STEM+"-render.json"),result)
    print(result["queries"],len(result["browser"]["runs"]),result["hits"])
