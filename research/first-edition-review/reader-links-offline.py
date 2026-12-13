"""Check the committed transport, link and fragment receipts without access to cached upstream files."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from urllib.parse import urldefrag

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CAT="docs/.vitepress/theme/data/catalog.json"


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def digest(data):
    return sha256(data).hexdigest()


def get(name):
    return json.loads((HERE/name).read_bytes())


def check():
    verified=get("reader-links-checked.json")
    proof=get("reader-links-evidence.json")
    port=get("reader-links-transport.json")
    prior=get("lab58-version-transport.json")
    pages=get("reader-fragments-render.json")
    checked=get("reader-fragments-checked.json")
    version=pages["commit"]
    base=pages["baseline"]
    assert checked["revision"]==version
    assert verified["commit"]==proof["commit"]==checked["baseline"]==base
    assert prior["prepared"]["commit"]==proof["previous"]
    assert proof["catalog"]==digest(git("show",base+":"+CAT))
    assert pages["catalog"]==digest(git("show",version+":"+CAT))
    assert pages["driver"]==digest((HERE/"reader-fragments-render.mjs").read_bytes())
    assert checked["evidence"]==digest((HERE/"reader-links-evidence.json").read_bytes())
    assert checked["render"]==digest((HERE/"reader-fragments-render.json").read_bytes())
    assert verified["driver"]==digest((HERE/"reader-links-check.py").read_bytes())
    for group in (proof["scripts"],checked["drivers"],verified["inputs"]):
        for file,expected in group.items():
            assert digest((HERE/file).read_bytes())==expected,file
    assert not pages["full_build"] and not pages["uploaded"]
    assert port["prepared"]["review_sha256"]==digest((HERE/"reader-links-checked.json").read_bytes())
    assert port["prepared"]["driver"]==digest((HERE/"preview-transport.py").read_bytes())
    assert port["prepared"]["commit"]==base==port["reader"]["commit"]
    for row in (port,prior):
        assert row["read_back"]==row["prepared"]["tree_deployed"]
        assert not row["uploaded"] and not row["reader"]["online"]
        assert row["prepared"]["rehearsal"] and not row["prepared"]["deployable"]
        assert row["reader"]["checks"]+row["other"]["files"]==row["read_back"]["files"]
        assert sum(row["reader"]["bytes"].values())+row["other"]["bytes"]==row["read_back"]["bytes"]
    assert port["reader"]["counts"]["search_part"]-prior["reader"]["counts"]["search_part"]==3
    assert port["read_back"]["files"]-prior["read_back"]["files"]==3
    assert port["other"]["suffixes"]==prior["other"]["suffixes"]
    assert {k:v for k,v in port["reader"]["counts"].items() if k!="search_part"}=={
        k:v for k,v in prior["reader"]["counts"].items() if k!="search_part"}
    records={r["url"]:r for r in proof["records"] if r["uses"]}
    n=proof["totals"]
    assert len(records)==n["addresses"]
    assert Counter(r["requests"][-1]["outcome"] for r in records.values())==n["after"]
    assert sum(len(r["uses"]) for r in records.values())==n["occurrences"]
    expected={(url,frag) for url,r in records.items() for _,frag in r["uses"] if frag}
    lines=set()
    for url,r in records.items():
        for low,high in r.get("intervals",[]):
            assert 1<=low<=high<=r["line_requests"][-1]["lines"]
            lines.add((url,f"L{low}"+(f"-L{high}" if high!=low else "")))
    remaining=set()
    issues=set()
    for row in checked["results"]:
        u=row["url"]
        request=row["attempts"][-1]
        assert request["status"]==200 and not request.get("error")
        for fragment in request["fragments"]:
            remaining.add((u,fragment))
            if request["kind"]=="pdf":
                assert 1<=int(fragment.removeprefix("page="))<=request["pages"]
            if fragment in request["missing"] and fragment not in request.get("prefixed",[]):
                issues.add((u,fragment))
    assert expected==lines|remaining and not lines & remaining
    assert issues==set(map(tuple,checked["unmatched"]))
    after=Counter((u,key,f) for u,r in records.items() for key,f in r["uses"])
    edits=Counter()
    for page in pages["pages"]:
        assert page["source"]==digest(git("show",version+":"+page["path"]))
        assert page["old_source"]==digest(git("show",base+":"+page["path"]))
        key=page["id"]
        for old,new in zip(page["old_links"],page["links"],strict=True):
            if old==new:
                continue
            u,f=urldefrag(old)
            v,g=urldefrag(new)
            observed=checked["proposed"][v]
            assert observed["status"]==200 and not observed["missing"]
            if g:
                assert g in observed["fragments"]
            if u==v and not g:
                assert f in ("v280","v291") and observed["same_id_count"]>1
            assert after[u,key,f]>0
            after[u,key,f]-=1
            after[v,key,g]+=1
            edits[key]+=1
    changed=checked["comparison"]
    assert edits==changed["changed"] and after.total()==n["occurrences"]
    present={(u,f) for (u,_,f),count in after.items() if count>0}
    assert not present & issues
    assert len({u for u,f in present})==changed["urls"]
    assert sum(bool(f) for u,f in present)==changed["distinct_after"]
    assert sum(k for (u,key,f),k in after.items() if f)==changed["remaining_fragment_placements"]
    return dict(base=base,source=version,changed=edits.total(),addresses=changed["urls"],
                headings=sum(r["headings"] for r in pages["pages"]),formulas=sum(r["formulas"] for r in pages["pages"]),
                panels=sum(r["entries"] for r in pages["pages"]),transport=port["read_back"],online=False)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    print(check())
