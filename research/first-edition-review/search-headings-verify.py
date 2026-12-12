"""Join both site builds, search metadata, keyboard tests and archive replay at one revision."""
from html import unescape
from importlib import import_module
from pathlib import Path
import re
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

PREFIX = "search-headings-"


def file(name):
    return HERE / (PREFIX + name + ".json")


def load(name):
    return read(file(name))


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def inspect(stage, before):
    stamp = load("stage")
    head = stamp["commit"]
    index = load("index")
    engine = import_module("joint-evidence-stage")
    assert stamp["git_objects"] == engine.inputs(head)
    assert digest(stage / "manifest.json") == stamp["manifest_sha256"]
    assert not stamp["uploaded"] and load("build")["commit"] == stamp["regular"] == head
    assert load("test")["commit"] == head and load("test")["tests"] == load("test")["pass"]
    assert not any(load("test")[k] for k in ["fail", "skipped", "todo", "cancelled"])
    assert load("assets")["staged_trees"] == stamp["trees"]
    assert load("assets")["normal_tree"] == load("normal-tree")["tree"]
    assert index["priorCommit"] == read(HERE / "meta-step-stage.json")["commit"]
    assert engine.tree(before / "pages") == read(HERE / "meta-step-stage.json")["trees"]["pages"]
    assert index["commit"] == head and index["driver"] == digest(HERE / (PREFIX + "index.mjs"))
    assert index["normal"]["headingDigest"] == index["pages"]["headingDigest"]
    assert load("verified")["content_commit"] == head
    assert load("verified")["rows"] == load("downloads")["archives"] == 194
    assert load("search")["commit"] == head and load("search")["plan"] == digest(file("search-cases"))
    assert load("search")["first16Identical"] == load("search")["identicalHitSets"] == load("search")["total"]
    assert load("payload")["stage_tree"] == stamp["trees"]["pages"]
    assert load("payload")["driver"] == digest(HERE / "pages-payload.py")
    assert load("payload")["files_checked"] + len(load("payload")["skipped"]) == stamp["trees"]["pages"]["files"]
    assert load("payload")["tar_bytes"] <= 1_000_000_000 and not load("payload")["uploaded"]
    script = import_module("search-headings-reader")
    assert index["plan"] == digest(script.PLAN) and len(load("titles")) == 20
    for title, planned in zip(load("titles"), load("search-cases")["targets"][-20:], strict=True):
        assert all(title[k] == planned[k] for k in ["target", "query"])
    catalog = ROOT / "docs/.vitepress/theme/data/catalog.json"
    assert catalog.read_bytes() == git("show", head + ":docs/.vitepress/theme/data/catalog.json")
    placements = read(HERE / "meta-step-code.json")
    assert git("rev-parse", head + ":labs").decode().strip() == placements["labs"]
    assert digest(catalog) == index["catalog"] == placements["catalog"]
    book = {row["id"]: row for row in read(catalog)}
    assert {r[0] for r in placements["checks"]} == {i for i, p in book.items() if p.get("code")}
    routes = import_module("context-routes")
    answers = import_module("exercise-entries")
    count = 0
    for mode, folder in [("normal", stage.parent/"normal"), ("pages", stage/"pages")]:
        proof = load("reader-" + mode)
        assert proof["commit"] == head and proof["plan"] == digest(script.PLAN)
        assert proof["driver"] == digest(script.SCRIPT) and proof["checker"] == digest(Path(script.__file__))
        assert all(digest(stage.parent/p) == sha for p, sha in proof["shots"].items())
        for name, sha in proof["paths"].items():
            assert digest(folder / (name if name.endswith(".md") else name + ".html")) == sha
        script.verify(proof, load("titles"))
        count += len(proof["cases"])
        assert routes.check(folder) == read(HERE/"meta-step-routes.json")
        assert answers.audit(folder) == placements["entries"]
        for page_id, category, rel, kind, _oid in placements["checks"]:
            page = book[page_id]
            assert page["kind"] == category and page["code"] == rel
            text = (folder/"zh-cn"/(page["slug"]+".html")).read_text("utf8")
            link = "https://github.com/DocJlm/llm-from-zero/" + kind + "/main/" + rel
            assert link == page["codeLink"] and link in {unescape(h) for h in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"', text)}
    summary = dict(commit=head, driver=digest(Path(__file__)), titles=len(load("titles")), keyboard=count,
                   indexed_sections=index["pages"]["sections"], queries=load("search")["total"],
                   tests=load("test")["pass"], code_links=len(placements["checks"]),
                   routes_reference=digest(HERE/"meta-step-routes.json"), code_reference=digest(HERE/"meta-step-code.json"),
                   site=load("verified")["builds"][0], files=load("payload")["files_checked"],
                   inputs={k:digest(file(k)) for k in [
                       "stage","build","test","normal-tree","assets","verified","release","downloads",
                       "commands","payload","reader-normal","reader-pages","index","titles","search","search-cases"]})
    write(file("review"), summary)
    print(head, count, summary["queries"], summary["code_links"], summary["site"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    inspect(*[Path(p).resolve(strict=True) for p in sys.argv[1:]])
