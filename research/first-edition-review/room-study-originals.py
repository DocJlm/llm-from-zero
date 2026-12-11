"""Reproduce selected Lab118–120 tasks from six HTTP downloads in separate folders."""
from collections import Counter
from fractions import Fraction
from itertools import product
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import build_opener, ProxyHandler
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, read, digest, write

LABS = ["labs/118-controlled-comparisons","labs/119-failure-evidence","labs/120-research-records"]


def command(root, *args, code=0):
    response = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=root, capture_output=True)
    assert response.returncode == code,(args, response.returncode, response.stderr[-400:])
    if response.stdout:
        return json.loads(response.stdout)
    return response.stderr.decode("utf8")


def fetch(work):
    browser = build_opener(ProxyHandler({}))
    packages, roots = {}, []
    for slug in ["controlled-comparisons","failure-evidence","research-records"]:
        entries = read(HERE/"lab-deliverables.json")["materials"][slug]["packages"]
        for name, record in entries.items():
            local = work/Path(name).name
            with browser.open("http://127.0.0.1:4270/llm-from-zero/"+name, timeout=20) as response:
                local.write_bytes(response.read())
            assert digest(local) == record["sha256"] == digest(ROOT/"docs/public"/name)
            dest = work/(local.stem+"-test")
            with ZipFile(local) as z:
                assert z.testzip() is None
                assert all(dest in (dest/k).resolve().parents for k in z.namelist())
                z.extractall(dest)
                packages[name] = dict(sha256=digest(local),members=len(z.namelist()))
            root = dest if (dest/"labs").is_dir() else dest/local.stem
            assert (root/"labs").is_dir()
            roots.append(root)
    assert len(packages)==6
    return packages, roots


def compare(first, extra):
    src = Path(LABS[0])
    table = first/src/"author-table-v1.json"
    assert digest(table)==digest(extra/src/table.name)
    results = {}
    for change, expected in [("baseline",None),("reorder",None),("drop","four_conditions_required"),
                              ("remove","unmatched_question_ids"),("blank","complete_binary_scores_required"),
                              ("flip",None)]:
        data = read(table)
        if change == "reorder":
            data["cells"].reverse()
            data["questions"].reverse()
            cell=data["cells"][1]
            cell["scores"] = dict(reversed(cell["scores"].items()))
        elif change == "drop":
            data["cells"].pop()
        elif change == "remove":
            data["cells"][1]["scores"].pop("Q6")
        elif change == "blank":
            data["cells"][1]["scores"]["Q6"] = None
        elif change == "flip":
            data["cells"][3]["scores"]["Q6"] = 0
        write(first/"case.json",data)
        raw = command(first,src/"compare_v1.py","--input","case.json","--output",change,code=int(expected is not None))
        if expected:
            assert expected in raw and not (first/change).exists()
            results[change]=expected
        else:
            results[change]=[raw[k]["interaction_difference_of_differences"] for k in ("question","parent")]
            assert raw["separate_next_stream_equal"] and not raw["shared_next_stream_equal"]
    assert results["baseline"]==results["reorder"]==["1/8","1/12"] and results["flip"]==["0","0"]
    matrix = {str(c["a"])+str(c["b"]):list(c["scores"].values()) for c in read(table)["cells"]}
    for hide in matrix:
        got=command(extra,src/"missing_cell.py","--hide",hide)
        assert got["number_of_completions"]==256
        results[hide]={}
        for mode in ("question","parent"):
            counts = Counter()
            for bits in product((0,1),repeat=8):
                rows = {**matrix,hide:bits}
                changes = [a+d-b-c for a,b,c,d in zip(*(rows[k] for k in ("00","10","01","11")),strict=True)]
                x = Fraction(sum(changes),8) if mode=="question" else Fraction(2*sum(changes[:4])+sum(changes[4:]),12)
                counts[str(x)] += 1
            assert counts == got[mode]["counts"]
            results[hide][mode] = [got[mode]["minimum"],got[mode]["maximum"],got[mode]["zero"]]
    return results


def critical(tail):
    lo, hi = 0., 10.
    for _ in range(70):
        mid = (lo+hi)/2
        if math.erfc(mid/math.sqrt(2))/2 > tail:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def intervals(current, old):
    src = Path(LABS[1])
    evidence = [v for item in read(old/src/"archived-cases-v1.json")["cases"] for v in item["evidence"]]
    assert len(evidence)==6
    for v in evidence:
        assert digest(ROOT/v["path"]) == v["sha256"] and (ROOT/v["path"]).stat().st_size == v["bytes"]
    assert digest(old/src/"interpret_v1.py")==digest(current/src/"interpret_v1.py")
    name="normal-scenarios-v1.json"
    command(old,src/"interpret_v1.py","--input",src/name,"--output","original")
    results, guards = {}, []
    for file in (name,"boundary-scenarios-v2.json"):
        for alpha in (.01,.05,.1):
            data=read(current/src/file)
            data["alpha"]=alpha
            write(current/"my.json",data)
            test=file[:-5]+"-"+str(alpha)
            got=command(current,src/"interpret_v2.py","--input","my.json","--output",test)
            assert got==read(current/test/"summary.json")
            if file==name and alpha==.05:
                assert read(current/test/"report.json")["cases"]==read(old/"original/report.json")["cases"]
            results[test] = {}
            for row, output in zip(data["cases"],got["cases"],strict=True):
                assert row["id"]==output["id"]
                m,s=row["estimate"],row["known_se"]
                decisions = []
                for key,k in (("zero_difference",1),("equivalence",2)):
                    item=output[key]
                    assert item["interval_level"]==1-k*alpha
                    half=s*critical(k*alpha/2)
                    for a,b in zip(item["interval"],(m-half,m+half),strict=True):
                        assert abs(a-b)<1e-14
                    gap=abs(m)-half if k==1 else .2-abs(m)-half
                    if abs(gap)<1e-14:
                        assert item["reject"] is None
                        guards.append([row["id"],key,alpha])
                    else:
                        assert item["reject"] is (gap>0)
                    decisions.append(item["reject"])
                results[test][row["id"]] = decisions
    assert guards==[["equivalence_guard","equivalence",.05],["zero_guard","zero_difference",.05]]
    return dict(groups=results,near=guards,old_evidence=len(evidence))

def records(first, extra):
    src=Path(LABS[2])
    exe=src/"record_packet_v1.py"
    assert digest(first/exe)==digest(extra/exe)
    created=command(first,exe,"build","--spec",src/"record-spec-v1.json",
                    "--resources",src/"author-resources-v1.json","--output","packet")
    fingerprint=digest(first/"packet/manifest.json")
    assert created["manifest_sha256"]==fingerprint
    args=(exe,"verify","--packet","packet","--expected-manifest-sha256")
    assert command(first,*args,fingerprint)["manifest_sha256"]==fingerprint
    command(first,*args,"0"*64,code=1)
    path=first/"packet/inspection.json"
    path.write_bytes(path.read_bytes()+b" ")
    command(first,*args,fingerprint,code=1)
    five=command(extra,src/"exercise_packets.py","--output","five")
    saved=(extra/"five/first-sha256.txt").read_text().strip()
    checks={}
    for name,obj in five["results"].items():
        result=command(extra,src/"check_packet.py","--packet",Path("five")/name,
                       "--expected-manifest-sha256",saved,code=int(name!="unaltered"))
        assert result==obj
        checks[name]=[obj[k] for k in ("internal_consistency","exact_file_set","manifest_matches_saved","accepted")]
    assert len(checks)==5
    timeline={}
    for t in range(150,181):
        row=command(extra,src/"vary_release.py","--second",str(t))
        expected=[240+max(0,t-160),350+t-150,480+2*(t-150)]
        for confirmed,key in enumerate(("last_observation","release_confirmed")):
            r=row[key]
            assert [r["union_seconds"],r["sum_seconds"],r["gpu_a"]["known_device_seconds"]]==expected,(t,r)
            assert r["observed_allocations_complete"] is bool(confirmed)
            assert [r["end"],r["last_observed"]]==([t,None] if confirmed else [None,t])
        timeline[str(t)]=expected
    for t in (149,181):
        command(extra,src/"vary_release.py","--second",str(t),code=2)
    return dict(baseline=fingerprint,refused=["prior hash","changed inspection","149","181"],five=checks,timeline=timeline)


def main():
    with TemporaryDirectory() as tmp:
        packages, roots=fetch(Path(tmp).resolve())
        report = dict(packages=packages,python=sys.version.split()[0],checker=digest(Path(__file__)))
        for name,fn,index in [("compare",compare,0),("intervals",intervals,2),("records",records,4)]:
            report[name]=fn(*roots[index:index+2])
            print(name, "OK",flush=True)
        write(HERE/"room-study-originals.json",report)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
