"""Check physical PDF ranges, section ids, renamed targets and the PyTorch heading collisions."""
from collections import Counter
from importlib import import_module
from urllib.parse import urldefrag,urlsplit
from pathlib import Path
import json
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write
review=import_module("reader-link-review")
fragments=import_module("reader-fragments")
scan=review.scan
D2="https://d2l.ai/chapter_mdl-information-theory/mdl-information-theory.html"
OLD="https://en.d2l.ai/chapter_appendix-mathematics-for-deep-learning/information-theory.html"
SRE="https://sre.google/sre-book/monitoring-distributed-systems/"
TORCH="https://pytorch.org/get-started/previous-versions/"


def update(url,fragment):
    if url==OLD:
        return D2,("the-kullbackleibler-divergence" if fragment=="kullback-leibler-divergence" else fragment)
    if url==SRE and fragment=="the-four-golden-signals":
        return SRE,"xref_monitoring_golden-signals"
    if url==TORCH and fragment in ("v280","v291"):
        return TORCH,""
    return url,fragment


def audit(cache):
    original=HERE/"reader-links-evidence.json"
    proof=read(original)
    refs={x["url"]:x["uses"] for x in proof["records"] if x["uses"]}
    intended=fragments.inventory(refs)
    original_rows=review.history([cache/"fragment-scan.log"])
    fixes=review.history([cache/"fragment-fix.log"])
    assert fixes.keys()=={D2,SRE,TORCH}
    assert intended.keys()==original_rows.keys()
    counts=Counter()
    missing=set()
    rows=[]
    for url,events in sorted(original_rows.items()):
        state=events[-1]
        assert state["status"]==200 and "error" not in state
        assert set(state["fragments"])==intended[url]
        assert state["bytes"] and len(state["sha256"])==64
        count=len(state["fragments"])
        counts[state["kind"]+"_files"]+=1
        if state["kind"]=="pdf":
            assert not state["missing"] and all(0<int(s[5:])<=state["pages"] for s in state["fragments"])
            counts["page_targets"]+=count
            counts["raw_pdf_files"]+=int(state["via_raw"])
        else:
            prefixed=set(state.get("prefixed",[]))
            if prefixed:
                assert urlsplit(url).hostname=="github.com" and prefixed<=set(state["missing"])
            counts["literal_ids"]+=count-len(state["missing"])
            counts["github_prefixed"]+=len(prefixed)
            missing.update((url,f) for f in state["missing"] if f not in prefixed)
        rows.append(dict(url=url,attempts=events))
    assert missing=={(TORCH,"v280"),(TORCH,"v291"),(SRE,"the-four-golden-signals"),(OLD,"kullback-leibler-divergence")}
    def latest(u):
        data=fixes[u][-1]
        assert data["status"]==200 and data["missing"]==[] and data["kind"]=="html"
        return data
    for u,f in missing|{(OLD,"entropy"),(OLD,"cross-entropy")}:
        new,frag=update(u,f)
        if frag:
            assert frag in latest(new)["fragments"]
    torch=latest(TORCH)
    assert sorted(torch["version_headings"])==[["v2.8.0","v260"],["v2.9.1","v260"]] and torch["same_id_count"]>1
    commands=torch.pop("cpu_and_cu126")
    assert set(commands)=={"2.8.0","2.9.1"}
    for version,payload in commands.items():
        items="".join(payload).splitlines()
        for platform in ("cpu","cu126"):
            assert any(f"torch=={version} " in s and s.endswith("/"+platform) for s in items)
    torch["checked_install_groups"]={k:["cpu","cu126"] for k in sorted(commands)}
    counts["unmatched_before"]=len(missing)
    counts["placements_before"]=sum(len([f for _,f in refs[u] if f in s]) for u,s in intended.items())
    counts["affected_before"]=sum((u,f) in missing for u in refs for _,f in refs[u])
    assert counts["placements_before"]==proof["totals"]["other_fragments"]
    assert sum(counts[k] for k in ("literal_ids","github_prefixed","unmatched_before","page_targets"))+proof["totals"]["line_intervals"]==proof["totals"]["unique_fragments"]
    return dict(baseline=proof["commit"],evidence=digest(original),counts=counts,
                drivers={p.name:digest(p) for p in (Path(__file__),HERE/"reader-fragments.py",HERE/"reader-link-review.py")},
                unmatched=sorted(missing),proposed={k:v[-1] for k,v in fixes.items()},results=rows)


def apply_changes(rendered):
    proof=read(HERE/"reader-links-evidence.json")
    before=Counter((r["url"],page,f) for r in proof["records"] for page,f in r["uses"])
    delta=Counter()
    changed=Counter()
    for row in rendered["pages"]:
        key=row["id"]
        prior=Counter((u,f) for u,page,f in before.elements() if page==key)
        # The full HTML also has one site attribution outside main and the source panel.
        # Only sources and article Markdown are rerendered here.
        attribution=("https://github.com/datawhalechina/easy-vibe","")
        assert prior[attribution]==1
        del prior[attribution]
        updated=Counter(urldefrag(u) for u in row["links"] if not scan.own(urldefrag(u).url))
        assert prior==Counter(urldefrag(u) for u in row["old_links"] if not scan.own(urldefrag(u).url)),key
        assert updated==Counter(update(u,f) for u,f in prior.elements()),key
        for u,f in prior.elements():
            new,target=update(u,f)
            if (u,f)!=(new,target):
                changed[key]+=1
                delta[(u,key,f)]-=1
                delta[(new,key,target)]+=1
    assert len(changed)==7 and sum(changed.values())==11
    final=before+delta
    assert final.total()==before.total()
    assert not any(u==OLD for u,_,_ in final)
    assert all(update(u,f)==(u,f) for u,p,f in final)
    return dict(changed=changed,remaining_fragment_placements=sum(1 for u,p,f in final.elements() if f),
                distinct_after=len({(u,f) for u,p,f in final if f}),urls=len({u for u,p,f in final}))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=audit(Path(sys.argv[1]))
    if len(sys.argv)>2:
        rendering=Path(sys.argv[2])
        doc=read(rendering)
        assert doc["baseline"]==result["baseline"] and doc["catalog"]==digest(scan.CAT)
        result.update(render=digest(rendering),revision=doc["commit"],comparison=apply_changes(doc))
    write(HERE/"reader-fragments-checked.json",result)
    print(result["counts"],result.get("comparison"))
