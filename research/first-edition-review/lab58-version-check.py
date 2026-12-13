"""Cross-check the two local previews, the actual HTML downloads and the browser evidence."""
from collections import Counter,defaultdict
from html import unescape
from importlib import import_module
from pathlib import Path
import re
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

NAME = "lab58-version"
ARCHIVE = "labs/reinforcement-experiments/reinforcement-experiments.zip"
PUBLIC = ROOT/"docs/public"
SPEC = read(ROOT/"scripts/pages-downloads.json")
NORMAL,STAGED = "normal","pages"


def item(label):
    return HERE/f"{NAME}-{label}.json"


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT).decode().strip()


def archive_table():
    table = {}
    for line in (PUBLIC/"labs/archive-checksums.txt").read_text("utf8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        sha,name = line.split()
        assert name not in table and len(sha)==64
        table[name] = sha
    return table


def checks(root):
    inputs = [item(name) for name in ("index","search","browser-normal","browser-pages","downloads","pages-downloads",
                                    "python3.12.10","python3.12.14")]
    index,search,first,second,allzip,local,a,b = map(read,inputs)
    commit = index["commit"]
    assert index["localPreview"]==search["localPreview"] and not index["localPreview"]["deployable"]
    assert not git("diff","--name-only",commit,"--","docs","scripts","labs","package.json","package-lock.json","preview.config.mjs")
    assert len(set(t["commit"] for t in (index,search,first,second,allzip,local)))==1
    assert a["archive"]==b["archive"]==digest(PUBLIC/ARCHIVE)
    assert a["driver"]==b["driver"]==digest(HERE/"lab58-version-pack.py")
    assert a["unchanged"]==b["unchanged"]==165
    assert a["changed"]==b["changed"]==["START.txt","labs/58-policy-gradient-tree/README.md"]
    assert a["lecture"]==b["lecture"]==digest(ROOT/"docs/zh-cn/course/11-reinforcement/policy-gradients-from-expectations.md")
    assert a["own"]==b["own"] and a["own"]["checks"]==30 and a["own"]["finite_difference_coordinates"]==18
    assert [c["exit"] for c in a["calls"]]==[0]*6
    assert [c["exit"] for c in b["calls"]]==[0,0,0,1,0,1]
    assert a["historical_report"]==b["historical_report"]==a["new_report"]!=b["new_report"]
    assert a["report_difference"]==[] and b["report_difference"]==["software"]
    assert a["archive"]==read(HERE/"part11-bundle.json")["sha256"]
    assert not first["release_intercepted"] and second["release_intercepted"]
    assert first["intercepted"]==[] and len(second["intercepted"])==3
    assert index["driver"]==digest(HERE/"local-preview-index.mjs")
    assert search["checker"]==digest(HERE/"local-preview-search.mjs")
    assert search["total"]==search["identicalHitSets"]==731
    assert [q["first"] for q in search["targets"][-1:]]==index["added"]
    live = {row["path"]:row for row in allzip["files"]}
    small = {row["path"]:row for row in local["files"]}
    rel = {row["path"]:row for row in SPEC["release"]}
    history = {row["path"]:row for row in SPEC["history"]}
    assert len(rel)==29 and len(history)==20
    assert len(live)==allzip["archives"]==197 and len(small)==local["archives"]==168
    assert set(live)==set(small)|set(rel) and set(live).isdisjoint(history)
    assert small=={k:v for k,v in live.items() if k not in rel}
    assert live[ARCHIVE]["sha256"]==a["archive"] and live[ARCHIVE]["archive_members"]==167
    assert ARCHIVE in rel and ARCHIVE not in small
    before=read(HERE/"episode-stop-downloads.json")
    past={row["path"]:row["sha256"] for row in before["files"]}
    assert set(live)==set(past) and {k for k in past if live[k]["sha256"]!=past[k]}=={ARCHIVE}
    assert a["previous"]==b["previous"]==past[ARCHIVE]
    extra = [item("faults"),HERE/"episode-stop-regression.json",HERE/"part11-bundle.json"]
    faults,prior_run,pack = map(read,extra)
    inputs.extend(extra)
    assert faults["archive"]==pack["sha256"]==a["archive"]
    assert faults["driver"]==digest(HERE/"lab58-version-faults.py") and faults["interpreter"]==a["interpreter"]
    assert len(faults["negative"])==12 and faults["unmodified_passes"]==13
    assert prior_run["archive"]==a["previous"] and prior_run["commands"]==26
    assert prior_run["driver"]==digest(HERE/"episode-stop-regression.py")
    assert prior_run["labs"]["58"]["new_report"]==a["historical_report"]
    assert all(row["byte_identical"] for row in prior_run["labs"]["65"]["checkpoints"].values())
    table = archive_table()
    assert all(table[k]==v["sha256"] for k,v in live.items())
    for key,val in rel.items():
        assert val["bytes"]==live[key]["bytes"] and val["sha256"]==live[key]["sha256"]
    for key,val in history.items():
        assert digest(PUBLIC/key)==val["sha256"] and (PUBLIC/key).stat().st_size==val["bytes"]
    assert not allzip["missing"] and not local["missing"]
    assert allzip["relative_references"]==825
    assert not first["failures"] and not second["failures"]
    shots = {}
    result = {}
    links = import_module("production-links-20261209")
    for i,(kind,browser,downloads) in enumerate([(NORMAL,first,allzip),(STAGED,second,local)]):
        stamp = root/(kind+"-preview.json")
        folder = root/kind
        build = read(stamp)
        assert digest(stamp)==browser["stamp"]==downloads["stamp"]==index["localPreview"][kind]
        assets = item("assets-"+kind)
        inputs.append(assets)
        direct = read(assets)
        assert direct["driver"]==digest(HERE/"local-preview-assets.py") and direct["commit"]==commit
        assert direct["kind"]==kind and direct["stamp"]==digest(stamp) and direct["port"]==browser["port"]
        assert direct["local_only"] and direct["checked"]==len(build["virtual"])
        assert direct["excluded_head_404"]==(49 if kind==STAGED else 0)
        assert build["kind"]==kind and build["commit"]==commit and not build["uploaded"] and not build["deployable"]
        assert build["publicTree"]==git("rev-parse",commit+":docs/public")
        assert build["driver"]==digest(HERE/"local-book-preview.mjs")
        assert browser["local_only"] and downloads["local_only"] and browser["port"]==downloads["port"]
        assert downloads["driver"]==digest(HERE/"local-preview-downloads.py")
        assert all(digest(HERE/k)==v for k,v in browser["files"].items())
        assert all(digest(folder/"zh-cn"/(s+".html"))==v for s,v in browser["pages"].items())
        assert browser["states"]==54 and browser["archive"]==a["archive"]
        assert len(browser["library"]["checks"])==2 and len(browser["search"]["cases"])==9
        assert len(browser["screenshots"])==12
        assert browser["prior_browser"]==digest(HERE/f"episode-stop-browser-{kind}.json")
        assert not browser["documents"]["errors"] and len(browser["documents"]["visits"])==3
        assert all(digest(root/k)==v for k,v in browser["screenshots"].items())
        shots[kind] = {k.removeprefix(kind+"-"):v for k,v in browser["screenshots"].items()}
        assert index[kind]["index"]==search["indexes"][i]["asset"]
        assert index[kind]["sections"]==9517 and index[kind]["math"]==20717
        links.DIST = folder
        data = links.check()
        data["build"] = commit
        assert not data["unresolved_body_targets"] and not data["mismatches"] and data["page_count"]==554
        external = defaultdict(set)
        pattern = r'<a\b[^>]*?\bhref="(https://github.com/DocJlm/llm-from-zero/releases/download/[^"]+)"'
        for f in (folder/"zh-cn").rglob("*.html"):
            for href in re.findall(pattern,f.read_text("utf8")):
                external[unescape(href)].add(f.relative_to(folder).as_posix())
        if kind==NORMAL:
            assert not external
        else:
            base = "https://github.com/DocJlm/llm-from-zero/releases/download/first-edition-rehearsal/"
            assert external=={base+Path(k).name:set(live[k]["from_pages"]) for k in rel}
        virtual = {e["path"]:e for e in build["virtual"]}
        assert len(virtual)==len(build["virtual"])
        archives = {f.relative_to(folder).as_posix() for f in (folder/"labs").rglob("*.zip")}
        assert archives.isdisjoint(virtual)
        archives.update(k for k in virtual if k.endswith(".zip"))
        assert archives==(set(live)|set(history) if kind==NORMAL else set(small))
        assert build["logical"]["bytes"]==build["tree"]["bytes"]+sum(v["bytes"] for v in virtual.values())
        assert build["logical"]["files"]==build["tree"]["files"]+len(virtual)
        if kind==STAGED:
            assert build["logical"]["bytes"]<=1_000_000_000
        result[kind] = dict(static_links=data,external_zips=len(external),zip_urls=downloads["archives"],
                          min_contrast=min(v["lowestContrast"] for v in browser["visits"]),
                          local_build={k:v for k,v in build.items() if k!="virtual"},
                          virtual_types=Counter(Path(k).suffix for k in virtual))
    assert result[NORMAL]["static_links"]==result[STAGED]["static_links"]
    assert shots[NORMAL].keys()==shots[STAGED].keys()
    test = (root/"test.log").read_text("utf8")
    tap = {k:int(v) for k,v in re.findall(r"^# (tests|pass|fail|cancelled|skipped|todo) (\d+)\s*$",test,re.M)}
    assert tap==dict(tests=637,**{"pass":637},fail=0,cancelled=0,skipped=0,todo=0)
    assert all(r["min_contrast"]>=4.5 for r in result.values())
    return dict(commit=commit,driver=digest(Path(__file__)),inputs={p.name:digest(p) for p in inputs},
                test=tap,test_log=digest(root/"test.log"),local_only=True,deployable=False,uploaded=False,
                screenshot_differences=[k for k,v in shots[NORMAL].items() if shots[STAGED][k]!=v],**result)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    result = checks(Path(sys.argv[1]))
    write(item("checked"),result)
    print(result[NORMAL]["static_links"]["body_local_links"],result["screenshot_differences"])
