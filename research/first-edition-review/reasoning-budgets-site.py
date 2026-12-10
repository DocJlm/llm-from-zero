"""Verify the four routes, keyboard exercise, downloaded code and current production index."""
import argparse
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, digest, read, write

ORIGIN = "http://127.0.0.1:4270"
BOOK = "/llm-from-zero/zh-cn/"
ARTICLES = {
    "papers/o1-learning-to-reason":"four-ballots",
    "models/openai-reasoning":"four-clean-runs",
    "models/gpt5-routing":"conditional-route",
    "labs/answer-routing":"matched-budget",
}


def verify(cli, work, cpu):
    work.mkdir(parents=True,exist_ok=True)
    static = import_module("production-links-20261209")
    audit = static.check()
    assert not audit["mismatches"] and not audit["unresolved_body_targets"]
    catalog = {row["slug"]:row for row in read(static.CATALOG)}
    articles = {}
    for slug, fragment in ARTICLES.items():
        rendered = static.DIST/"zh-cn"/(slug+".html")
        source = ROOT/"docs/zh-cn"/(slug+".md")
        with urlopen(ORIGIN+BOOK+slug,timeout=30) as response:
            html = response.read()
            assert response.status == 200 and html == rendered.read_bytes()
        assert b'katex-error' not in html and f'id="{fragment}"'.encode() in html
        articles[slug] = dict(source=digest(source),html=digest(rendered),sources=catalog[slug]["sources"])
    template = HERE/"reasoning-budget-browser.js"
    script = work/"run-browser.js"
    config = dict(origin=ORIGIN,work=work.as_posix(),includeRouting=True)
    script.write_text(template.read_text(encoding="utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    ui = import_module("kimi-sparse").exercise(cli,script)
    assert [x["width"] for x in ui["observations"]] == [320,390,1280] and not ui["errors"]
    assert all(x["states"] == 66 for x in ui["observations"])
    # Both reproduction commands operate on the bytes fetched through the rendered reader links.
    replay = import_module("answer-routing-replay").verify(work/"answer-routing.zip",work/"first-training.zip",cpu)
    for name, info in replay["archives"].items():
        assert digest(ROOT/"docs/public/labs"/Path(name).stem/name) == info["sha256"]
    write(HERE/"answer-routing-replay.json",replay)
    series = ROOT/"research/reading/openai-o-series-20261210.py"
    output = subprocess.check_output([sys.executable,"-B","-X","utf8",str(series),str(work/"card-ballots.zip")])
    assert b"30 22 14 0" in output
    downloads = {name:digest(work/name) for name in ("answer-routing.zip","first-training.zip","card-ballots.zip")}
    index = read(HERE/"reasoning-budgets-index.json")
    assert index["checker"] == digest(HERE/"split-ties-index.mjs")
    report = dict(docs_tree=subprocess.check_output(["git","rev-parse","HEAD:docs"],cwd=ROOT).decode().strip(),
                  catalog=audit["catalog"],counts=audit["kinds"],pages=audit["page_count"],
                  body_links=audit["body_local_links"],fragments=audit["local_fragments"],metadata=audit["checked"],
                  missing=audit["unresolved_body_targets"],mismatches=audit["mismatches"],static_checker=audit["checker"],
                  articles=articles,browser=ui,browser_script=digest(template),downloads=downloads,
                  screenshots={str(w):digest(work/f"sheet-{w}.png") for w in (320,390,1280)},
                  queries=index["priorChecks"]+len(index["hits"]),parts=index["parts"],search_entries=index["asset"]["documents"],
                  replay=digest(HERE/"answer-routing-replay.json"))
    write(HERE/"reasoning-budgets-site.json",report)
    print(report["pages"],report["counts"],report["body_links"],report["fragments"],report["queries"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli")
    parser.add_argument("work",type=Path)
    parser.add_argument("cpu",type=Path)
    args = parser.parse_args()
    verify(args.cli,args.work.resolve(),args.cpu.resolve(strict=True))
