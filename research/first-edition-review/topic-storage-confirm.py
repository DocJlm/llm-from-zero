"""Cross-check the stored measurements with each other and, optionally, with both live local previews."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, read, digest, write

BASE = "b696345c1fe70c1f43faf13763e5f1762ac566d6"
NAME = "topic-storage-"


def report(name):
    return read(HERE/(NAME+name+".json"))


def check(work=None):
    for tag in ("build","stage","test","assets","normal-tree","index","search","release","payload"):
        assert report(tag)["commit"]==BASE
    assert not report("stage")["uploaded"]
    tests = report("test")
    assert tests["tests"]==tests["pass"] and not any(tests[k] for k in ("fail","skipped","cancelled","todo"))
    checks = report("verified")
    assert checks["content_commit"]==BASE and checks["builds"][0]==checks["builds"][1]
    assert checks["rows"]==checks["release_files"]+checks["retained_files"]==196
    assert checks["archive_audit_sha256"]==digest(HERE/(NAME+"downloads.json"))
    assert checks["stage_clicks_sha256"]==digest(HERE/(NAME+"release.json"))
    assert checks["commands_sha256"]==digest(HERE/(NAME+"commands.json"))
    assert not report("downloads")["missing"]
    assert report("search")["total"]==report("search")["identicalHitSets"]==report("search")["first16Identical"]==726
    assert report("search")["targets"][-1]["first"]==report("index")["added"][0]
    addresses = report("urls")
    pack,requests = addresses["prepared"],addresses["addresses"]
    assert pack["commit"]==requests["commit"]==BASE and pack["rehearsal"] and not pack["uploaded"]
    assert pack["gzip_sha256"]==requests["transport"]==report("payload")["gzip_sha256"]
    assert pack["site"]["files"]==report("payload")["files"] and not requests["online"]
    assert sum(requests["counts"].values())==requests["checks"]
    cpu = report("cpu")
    five = report("five")
    path = "labs/neural-networks/neural-networks-v1.zip"
    sha = cpu["archive"]
    assert sha==five["archive_sha256"]==next(v["sha256"] for v in report("downloads")["files"] if v["path"]==path)
    assert digest(ROOT/"docs/public"/path)==sha
    assert digest(HERE/(NAME+"cpu.py"))==cpu["driver"]
    assert digest(HERE/"part04-reader-pack.py")==cpu["pack"]
    data = ROOT/"docs/.vitepress/theme/data"
    trace = read(data/"topic-storage.json")["trace"]
    graph = read(data/"topic-checkpoints.json")
    assert len(trace)==len(graph)==len(five["history"])==48
    by_result = Counter()
    for i,(row,record,observed) in enumerate(zip(graph,trace,five["history"],strict=True),1):
        selected = max(graph[:i],key=lambda v:v["hits"])
        assert record["step"]==row["step"]==observed["step"]==i and record["selected"]==selected["step"]
        assert row["hits"]==observed["valid_hits"] and row["loss"]==observed["valid_loss"]
        if row["step"]==record["selected"]:
            assert record["changed"]==0
            by_result["new_best"]+=1
        else:
            assert record["changed"]>0
            by_result["same_hits" if row["hits"]==selected["hits"] else "different_hits"]+=1
    assert by_result["same_hits"]==cpu["storage"]["same_hits_different_parameters"]
    a,b = [report("browser-"+kind) for kind in ("normal","pages")]
    assert a["archive"]==b["archive"]==sha and a["library"]==b["library"]
    assert a["commit"]==b["commit"]==BASE and a["search"]==b["search"]
    assert a["files"]==b["files"] and all(digest(HERE/k)==v for k,v in a["files"].items())
    for x,y in zip(a["runs"],b["runs"],strict=True):
        for k in ("initial","delayed","trials","dimensions","audioSize","table","code"):
            assert x[k]==y[k]
    assert len(a["screenshots"])==len(b["screenshots"])==9
    for name,h in a["screenshots"].items():
        assert h==b["screenshots"][name.replace("normal","pages")]
    if work is not None:
        for site in (a,b):
            for name,v in site["screenshots"].items():
                assert digest(work/name)==v
            for sample in site["runs"]:
                for name in sample["files"]:
                    assert digest(work/name)==sha
            with urlopen(f"http://127.0.0.1:{site['port']}/llm-from-zero/{path}",timeout=60) as response:
                assert response.status==200 and sha256(response.read()).hexdigest()==sha
    return dict(commit=BASE,script=digest(Path(__file__)),changed_weights=dict(by_result),
                browser_states=a["states"]+b["states"],identical_screenshot_pairs=len(a["screenshots"]),
                download_checks=sum(len(r["files"]) for s in (a,b) for r in s["runs"]),
                five_checks=sum(five["checks"].values()),links=checks["builds"],local_address_count=requests["checks"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    result = check(Path(sys.argv[1]) if len(sys.argv)>1 else None)
    dest = HERE/(NAME+"checked.json")
    if dest.exists():
        assert read(dest)==result
    else:
        assert len(sys.argv)==2
        write(dest,result)
    print(result)
