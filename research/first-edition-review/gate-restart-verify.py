"""Join Lab133 restart checks, lab downloads and both site builds."""
from collections import Counter
from html import unescape
from importlib import import_module
from pathlib import Path
import re
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

def file(tag):
    return HERE/f'gate-restart-{tag}.json'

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
    assert [row[:4] for row in placements]==[row[:4] for row in prior['checks']]
    changed=[row for row in placements if row not in prior['checks']]
    expected={next((ROOT/'labs').glob(str(n)+'-*/README.md')).relative_to(ROOT).as_posix()
              for n in range(130,136)}
    assert {row[2] for row in changed}==expected
    rerouted=[]
    for name in sorted(expected):
        path=ROOT/name
        doc=path.read_text("utf8")
        assert "candidate.md" not in doc
        assert git("show",head+":"+name)==path.read_bytes()
        for href in re.findall(r'\]\(([^)]+)\)',doc):
            if href.startswith(("http","#")):
                continue
            target=(path.parent/href.split("#")[0]).resolve()
            assert target.is_file() and target.is_relative_to(ROOT)
            if href.startswith("../../docs/zh-cn/"):
                rerouted.append([name,href])
                if "#" in href:
                    assert ("{#"+href.split("#")[1]+"}") in target.read_text("utf8")
    assert len(rerouted)>=10
    graph=import_module('context-routes')
    disclosures=import_module('exercise-entries')
    paths=graph.check(folders[0])
    assert paths==graph.check(folders[1]) and not paths['missing'] and paths['articles']==547
    assert len(paths['paths'])==367 and all(len(r)==2 for r in paths['paths'].values())
    entries=disclosures.audit(folders[0])
    assert entries==disclosures.audit(folders[1]) and not entries['literal_backticks']
    assert entries['categories']['course']['authored']==prior['entries']['categories']['course']['authored']+1
    assert entries['categories']['lab']['authored']==prior['entries']['categories']['lab']['authored']+1
    write(file('routes'),paths)
    write(file('code'),dict(commit=head,checker=digest(Path(__file__)),catalog=digest(catalog),
          labs=git('rev-parse',head+':labs').decode().strip(),baseline=digest(HERE/"meta-step-code.json"),changed=changed,formal_links=rerouted,entries=entries,
          placements=dict(Counter(r[1] for r in placements)),distinct_targets=len(set(r[2] for r in placements)),
          helpers={p.name:digest(p) for p in [Path(graph.__file__),Path(disclosures.__file__)]}))
    print('routes',paths['reached'],paths['edges'],'links',len(placements),flush=True)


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
    assert index["previous"] == read(HERE / "parallel-pairs-stage.json")["commit"]
    assert index["commit"] == head and index["driver"] == digest(HERE / "gate-restart-index.mjs")
    assert index["normal"]["headingDigest"] == index["pages"]["headingDigest"]
    assert record("verified")["content_commit"] == head
    assert record("release")["checker_sha256"] == digest(HERE / "release-downloads.py")
    assert record("verified")["rows"] == record("downloads")["archives"] == 196
    assert record("search")["commit"] == head and record("search")["plan"] == digest(file("search-cases"))
    assert record("search")["first16Identical"] == record("search")["identicalHitSets"] == record("search")["total"]
    assert record("payload")["stage_tree"] == stamp["trees"]["pages"]
    assert record("payload")["driver"] == digest(HERE / "pages-payload.py")
    assert record("payload")["files_checked"] + len(record("payload")["skipped"]) == stamp["trees"]["pages"]["files"]
    assert record("payload")["tar_bytes"] <= 1_000_000_000 and not record("payload")["uploaded"]
    prepared=record("urls")["prepared"]
    addresses=record("urls")["addresses"]
    assert head==prepared["commit"]==addresses["commit"] and prepared["trees"]==stamp["trees"]
    assert prepared["rehearsal"] and not prepared["uploaded"] and not addresses["online"]
    assert prepared["driver"]==digest(ROOT/"publishing/prepare.py")
    assert prepared["consumer"]==digest(ROOT/"publishing/site_release.py")
    assert addresses["checker"]==digest(ROOT/"publishing/check_site.py")
    assert prepared["gzip_sha256"]==record("payload")["gzip_sha256"]==addresses["transport"]
    assert addresses["checks"]==sum(addresses["counts"].values())
    assert addresses["counts"]["search_part"]==len(list((stage/"pages/assets/search").glob("*.json")))
    assert addresses["counts"]["course"]==180 and addresses["counts"]["lab"]==114
    sources(stage)
    assert index["normal"]["sections"] == index["normal"]["oldSections"] + 2
    assert index["added"] == [r["first"] for r in record("search")["targets"][-2:]]
    plans = record("search-cases")
    assert record("search")["total"] == len(read(HERE/plans["baseline"])["checks"]) + len(plans["targets"])
    reader = import_module("gate-restart-reader")
    cpu = record("cpu")
    assert cpu["driver"] == digest(HERE/"gate-restart-cpu.py")
    assert cpu["trainer"] == digest(ROOT/"labs/133-index-pool/train.py")
    assert cpu["program"] == digest(ROOT/"labs/133-index-pool/restart.py")
    assert [r["seed"] for r in cpu["runs"]] == [133,134,135]
    for r in cpu["runs"]:
        assert r["old_checkpoint_steps"] == 512 and r["final_model_optimizer_and_both_rng_equal"]
        assert r["history_kept"] == 256 and r["history_forgotten"] == 768
    assert record("zip")["checker"] == digest(HERE/"gate-restart-zip.py")
    assert record("zip")["sha256"] == digest(ROOT/"docs/public"/record("zip")["archive"])
    visited, searches = 0,0
    for mode,folder in [("normal",stage.parent/"normal"),("pages",stage/"pages")]:
        edge=record("small-"+mode)
        assert edge["driver"]==digest(HERE/"gate-restart-small.py") and edge["checker"]==digest(HERE/"gate-restart-small.js")
        assert edge["screenshot"]==digest(stage.parent/edge["shot"]) and edge["commit"]==head
        assert edge["answer"] and edge["closed"] and not edge["errors"]
        assert edge["end"]["coarse"] and edge["end"]["dark"] and not edge["end"]["overflow"]
        assert all(item["visible"] for item in edge["end"]["last"])
        proof = record("reader-"+mode)
        assert proof["commit"] == head and proof["driver"] == digest(Path(reader.__file__))
        assert proof["checker"] == digest(reader.SCRIPT) and proof["search_script"] == digest(HERE/"han-titles.js")
        assert all(digest(stage.parent/p) == h for p,h in proof["screens"].items())
        assert set(proof["pages"]) == set(reader.PAGES)
        for slug,h in proof["pages"].items():
            assert digest(folder/"zh-cn"/(slug+".html"))==h
        reader.verify(proof)
        for tag,part in [("gate","gate-restart"),("pair","glm-windows")]:
            assert proof["package"][tag]["archive"] == digest(stage.parent/f"{mode}-{part}.zip")
            assert proof["package"][tag]["archive"] == digest(ROOT/f"docs/public/labs/{part}/{part}.zip")
        assert proof["package"]["pair"]["report"] == read(HERE/"reader-125-135.json")["windows"]["reports"]["pair"]["sha256"]
        assert proof["package"]["gate"]["result"]["compared_steps"]==1024
        assert not proof["search"]["errors"]
        cases=proof["search"]["cases"]
        for row in cases:
            assert row["page"]==row["width"] and row["visible"] and row["focused"]
        assert sorted(row["query"] for row in cases)==sorted([r["query"] for r in plans["targets"][-2:]]*3)
        visited+=sum(len(v["links"]) for v in proof["visits"])
        searches+=len(cases)
    assert visited==36 and searches==12
    result=dict(commit=head,checker=digest(Path(__file__)),links=record("verified")["builds"][0],
                reader_zips=record("verified")["rows"],keyboard_jumps=visited,keyboard_searches=searches,
                cpu_seeds=len(cpu["runs"]),tests=record("test")["pass"],queries=record("search")["total"],
                code_links=sum(record("code")["placements"].values()),indexed_sections=index["normal"]["sections"],
                formula_counts=[index["normal"][k] for k in ["math","display"]],
                inputs={k:digest(file(k)) for k in ["test","build","stage","normal-tree","assets",
                      "verified","release","commands","downloads","payload","cpu","zip","code","routes",
                      "reader-normal","reader-pages","small-normal","small-pages","index","search","search-cases","ntfs","urls"]})
    write(file("review"),result)
    print({k:v for k,v in result.items() if k!="inputs"})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    inspect(Path(sys.argv[1]).resolve(strict=True))
