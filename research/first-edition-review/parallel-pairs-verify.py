"""Join the translation supplement, lab downloads and both site builds."""
from collections import Counter
from html import unescape
from importlib import import_module
from pathlib import Path
import re
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

def file(tag):
    return HERE/f'parallel-pairs-{tag}.json'

def record(tag):
    return read(file(tag))

def sources(stage):
    head=record('stage')['commit']
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=ROOT)
    catalog=ROOT/'docs/.vitepress/theme/data/catalog.json'
    assert git('show',head+':docs/.vitepress/theme/data/catalog.json')==catalog.read_bytes()
    names={}
    for line in git('ls-tree','-z','-r','-t',head,'--','labs').split(b'\0'):
        if line:
            meta,path=line.decode('utf8').split('\t',1)
            names[path]=meta.split()
    pages=read(catalog)
    placements=[]
    folders=[stage.parent/'normal',stage/'pages']
    for p in pages:
        name=p.get('code')
        if not name:
            assert p['kind']!='lab' and not p.get('codeLink')
            continue
        mode,kind,oid=names[name]
        assert (mode,kind) in [('040000','tree'),('100644','blob'),('100755','blob')]
        expected='https://github.com/DocJlm/llm-from-zero/'+kind+'/main/'+name
        assert p['codeLink']==expected
        for folder in folders:
            text=(folder/'zh-cn'/(p['slug']+'.html')).read_text('utf8')
            assert expected in {unescape(h) for h in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',text)},p['slug']
        placements.append([p['id'],p['kind'],name,kind,oid])
    prior=read(HERE/'meta-step-code.json')
    assert placements==prior['checks']
    graph=import_module('context-routes')
    disclosures=import_module('exercise-entries')
    paths=graph.check(folders[0])
    assert paths==graph.check(folders[1]) and not paths['missing'] and paths['articles']==547
    assert len(paths['paths'])==367 and all(len(r)==2 for r in paths['paths'].values())
    entries=disclosures.audit(folders[0])
    assert entries==disclosures.audit(folders[1]) and not entries['literal_backticks']
    assert entries['categories']['course']['authored']==prior['entries']['categories']['course']['authored']+1
    write(file('routes'),paths)
    write(file('code'),dict(commit=head,checker=digest(Path(__file__)),catalog=digest(catalog),
          labs=git('rev-parse',head+':labs').decode().strip(),unchanged_checks=digest(HERE/"meta-step-code.json"),entries=entries,
          placements=dict(Counter(r[1] for r in placements)),distinct_targets=len(set(r[2] for r in placements)),
          helpers={p.name:digest(p) for p in [Path(graph.__file__),Path(disclosures.__file__)]}))
    print('routes',paths['reached'],paths['edges'],'links',len(placements),flush=True)


def short_screen(work, mode, head):
    proof = read(work / ("small-"+mode+".json"))
    assert proof["commit"] == head and proof["checker"] == digest(HERE / "parallel-pairs-short.js")
    assert not proof["errors"] and [c["key"] for c in proof["checks"]] == ["keyboard", "touch"]
    assert len(proof["screens"]) == 6
    assert all(digest(work/p) == sha for p, sha in proof["screens"].items())
    for case in proof["checks"]:
        assert case["index"] == "2"
        keys = ["position", "word", "id"] if case["key"] == "keyboard" else []
        assert [r["name"] for r in case["events"]] == keys + ["list", "pair1", "pair5"]
        for row in case["events"]:
            assert row["hits"] == [True]*3 and row["overflow"] == 0
            if keys and not row["name"].startswith("pair"):
                assert row["focused"]
    write(file("short-"+mode), proof)


def inspect(stage):
    stamp = record("stage")
    head = stamp["commit"]
    index = record("index")
    engine = import_module("joint-evidence-stage")
    assert stamp["git_objects"] == engine.inputs(head)
    assert digest(stage / "manifest.json") == stamp["manifest_sha256"]
    assert not stamp["uploaded"] and record("build")["commit"] == stamp["regular"] == head
    assert record("test")["commit"] == head and record("test")["tests"] == record("test")["pass"]
    assert not any(record("test")[k] for k in ["fail", "skipped", "todo", "cancelled"])
    assert record("assets")["staged_trees"] == stamp["trees"]
    assert record("assets")["normal_tree"] == record("normal-tree")["tree"]
    assert index["priorCommit"] == read(HERE / "search-headings-stage.json")["commit"]
    assert index["commit"] == head and index["driver"] == digest(HERE / "parallel-pairs-index.mjs")
    assert index["normal"]["headingDigest"] == index["pages"]["headingDigest"]
    assert record("verified")["content_commit"] == head
    assert record("release")["checker_sha256"] == digest(HERE / "release-downloads.py")
    assert record("verified")["rows"] == record("downloads")["archives"] == 195
    assert record("search")["commit"] == head and record("search")["plan"] == digest(file("search-cases"))
    assert record("search")["first16Identical"] == record("search")["identicalHitSets"] == record("search")["total"]
    assert record("payload")["stage_tree"] == stamp["trees"]["pages"]
    assert record("payload")["driver"] == digest(HERE / "pages-payload.py")
    assert record("payload")["files_checked"] + len(record("payload")["skipped"]) == stamp["trees"]["pages"]["files"]
    assert record("payload")["tar_bytes"] <= 1_000_000_000 and not record("payload")["uploaded"]
    sources(stage)
    assert index["catalog"] == record("code")["catalog"]
    assert index["normal"]["sections"] == index["normal"]["oldSections"] + 4
    script = import_module("parallel-pairs-reader")
    saved = ROOT / "docs/public" / script.ZIP
    inventory, = [r for r in record("downloads")["files"] if r["path"] == script.ZIP.as_posix()]
    assert digest(saved) == inventory["sha256"]
    assert record("search")["targets"][-4:] and len(index["added"]) == 4
    assert index["added"] == [r["first"] for r in record("search")["targets"][-4:]]
    targets = [r["query"] for r in record("search-cases")["targets"][-4:]]
    plan = record("search-cases")
    baseline = read(HERE / plan["baseline"])
    assert record("search")["total"] == len(baseline["checks"]) + len(plan["targets"])
    cases, jumps, searches = 0, 0, 0
    fresh = read(ROOT / script.LAB / "results.json")
    for mode, folder in [("normal", stage.parent/"normal"), ("pages", stage/"pages")]:
        short_screen(stage.parent, mode, head)
        proof = record("reader-" + mode)
        assert proof["commit"] == head
        assert proof["checker"] == digest(script.SCRIPT) and proof["driver"] == digest(Path(script.__file__))
        assert proof["search_script"] == digest(HERE / "han-titles.js")
        assert all(digest(stage.parent/p) == sha for p, sha in proof["screens"].items())
        assert all(digest(folder/"zh-cn"/(slug+".html")) == sha for slug,sha in proof["pages"].items())
        assert digest(stage.parent/(mode+".zip")) == proof["package"]["sha256"] == digest(saved)
        assert proof["package"]["replay"] == fresh["corpus"] and proof["package"]["alignment"] == fresh["tests"]
        assert proof["package"]["altered_exit"] and proof["package"]["swapped_exit"]
        assert not proof["search"]["errors"] and len(proof["search"]["cases"]) == 12
        assert all(r["page"] == r["width"] and r["focused"] and r["visible"] for r in proof["search"]["cases"])
        assert sorted(r["query"] for r in proof["search"]["cases"]) == sorted(targets*3)
        script.verify(proof, fresh["cards"], read(ROOT/script.LAB/"cards.json"))
        cases += sum(len(r["cases"]) for r in proof["visits"])
        jumps += sum(len(r.get("arrivals",[])) for r in proof["visits"])
        searches += len(proof["search"]["cases"])
    summary = dict(commit=head, checker=digest(Path(__file__)), states=cases, row_checks=cases*6, jumps=jumps,
                   keyboard_searches=searches, indexed_sections=index["pages"]["sections"],
                   queries=record("search")["total"], tests=record("test")["pass"],
                   code_links=sum(record("code")["placements"].values()), site=record("verified")["builds"][0],
                   files=record("payload")["files_checked"], archives=record("verified")["rows"],
                   inputs={k:digest(file(k)) for k in [
                       "stage","build","test","normal-tree","assets","verified","release","downloads",
                       "commands","payload","reader-normal","reader-pages","index","search","search-cases",
                       "routes","code","ntfs","short-normal","short-pages"]})
    write(file("review"), summary)
    print({k:v for k,v in summary.items() if k!="inputs"})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    inspect(Path(sys.argv[1]).resolve(strict=True))
