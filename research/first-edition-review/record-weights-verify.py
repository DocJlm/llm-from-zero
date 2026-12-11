"""Trace the two builds, each reader case and the rendered evidence back to the reviewed source."""
import subprocess
from pathlib import Path
import sys

from part17_reader_zip import ROOT,HERE,read,digest,write

NAME = "record-weights"
def file(s):
    return HERE/(NAME+"-"+s+".json")


def audit():
    def data(k):
        return read(file(k))
    normal,tests,stage,final=map(data,("build","test","stage","staged"))
    head=normal["commit"]
    assert tests["commit"]==stage["commit"]==stage["regular"]==final["commit"]==head
    assert not stage["uploaded"] and not final["uploaded"]
    assert tests["tests"]==tests["pass"]==618 and not any(tests[k] for k in ("fail","skipped","todo","cancelled"))
    assert normal["exit"]==tests["exit"]==stage["exit"]==0
    assert stage["manifest_sha256"]==final["manifest"]
    assert stage["large_chunks_warning"] and normal["chunk_warning"]
    for path,sha in {**stage["git_objects"],"labs":normal["labs"]}.items():
        assert subprocess.check_output(["git","rev-parse",head+":"+path],cwd=ROOT).decode().strip()==sha
        assert subprocess.check_output(["git","rev-parse","HEAD:"+path],cwd=ROOT).decode().strip()==sha
    catalog=ROOT/"docs/.vitepress/theme/data/catalog.json"
    assert digest(catalog)==data("code")["catalog"]==data("sources")["catalog"]==data("routes")["catalog_sha256"]
    assert data("sources")==final["source_links"] and data("sources")["responses_sha256"]==digest(file("new-sources"))
    assert data("code")["commit"]==head and sum(data("code")["placements"].values())==300
    assert not data("routes")["missing"]
    assert data("links")["page_count"]==546 and not data("links")["unresolved_body_targets"]
    assert data("links")["body_local_links"]==final["body_links"] and data("links")["local_fragments"]==final["fragments"]
    assert data("pagers")["commit"]==head and final["forward"]==final["backward"]==179 and final["boundaries"]==16
    groups=data("entries")["categories"]
    assert all(v["pages"]==v["with_panels"] for v in groups.values())
    assert sum(r["pages"] for r in groups.values())==538 and data("entries")["without_panels"]=={}
    assert sum(v["authored"] for v in groups.values())==2805
    samples=data("cases")
    assert samples["checker"]==digest(HERE/"record-weights-cases.py")
    assert len(samples["splits"])==110 and len(samples["masks"])==64
    for suffix in ("storage","pairs"):
        note=ROOT/"research/reading"/("tinystories-"+suffix+"-20261211.json")
        item=read(note)
        assert (item.get("script") or item["checker"])==digest(note.with_suffix(".py"))
        assert item["facts"]==digest(ROOT/"labs/125-tinystories-audit/facts-v1.json")
        assert item["forward_calls"]==0
        if suffix=="storage":
            assert len(item["files"])==2 and item["different_parameter_arrays"]==108
            assert all(sum(row["bytes"].values())==48578813 for row in item["files"].values())
        else:
            assert len(item["groups"])==2 and item["bytes_read"]==1184433794
    ordinary=data("ordinary-browser")
    other=data("staged-browser")
    assert all(other[k]==v for k,v in ordinary.items() if k!="screenshots")
    assert ordinary["replay"]==digest(file("cases")) and len(ordinary["screenshots"])==9
    assert ordinary["script"]==digest(HERE/(NAME+".js")) and not ordinary["errors"]
    assert len(ordinary["hits"])==12 and len(ordinary["questions"])==36 and len(ordinary["totals"])==42
    changed=[k for k,v in ordinary["screenshots"].items() if other["screenshots"][k]!=v]
    pixels=data("pixels")
    assert pixels["script"]==digest(HERE/(NAME+"-pixels.py"))
    assert pixels["reports"]=={k:digest(file(k+"-browser")) for k in ("ordinary","staged")}
    assert {r["key"]:r["different_pixels"] for r in pixels["images"] if r["different_pixels"]}=={"1-390":6,"2-390":1}
    assert set(changed)=={"1-390","2-390"}
    offsets=[]
    for mode in ("ordinary","staged"):
        pos=data(mode+"-positions")
        assert pos["script"]==digest(HERE/"factuality-units-positions.js")
        assert len(pos["cases"])==8 and all(c["removed"] for c in pos["cases"])
        err=[r["delta"] for c in pos["cases"] for r in c["checks"]]
        assert len(err)==16 and max(err)<=2
        offsets.append(max(err))
    widths=data("ordinary-width")
    assert widths==data("staged-width") and widths["checker"]==digest(HERE/(NAME+"-width.py"))
    assert widths["live"]["checker"]==digest(HERE/(NAME+"-spot.js"))
    assert widths["layout"]["checker"]==digest(HERE/(NAME+"-layout.js"))
    assert widths["inline"]["checker"]==digest(HERE/(NAME+"-math.js"))
    assert all(not widths[k]["totals"][0]["bad"] for k in ("layout","inline"))
    before=data("spot-before")["rows"]
    after=widths["live"]["rows"]
    assert len(before)==len(after)==24 and len(set(row["slug"] for row in before))==21
    assert all(v["page"]==320 and v["outer"]<=1 for row in after for v in row["measurements"])
    downloads=read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")
    assert not downloads["missing"] and downloads["archives"]==184==final["downloads"]["checked_zip_targets"]
    idx=data("index")
    pages=data("pages")
    assert pages["checker"]==digest(HERE/"search-parts-pages.mjs") and idx["checker"]==digest(HERE/"split-ties-index.mjs")
    assert idx["priorChecks"]+len(idx["hits"])==final["queries"]==pages["probes"]==654
    assert [r["rank"] for r in idx["hits"][-4:]]==[1]*4 and not pages["changedTop16"]
    assert idx["terms"]==pages["terms"] and idx["asset"]["documents"]==pages["documents"]
    assert (idx["parts"],pages["parts"],pages["remapped"])==(182,183,2594)
    return dict(commit=head,checker=digest(Path(__file__)),uploaded=False,parts=pages["parts"],terms=idx["terms"],
                documents=pages["documents"],postings=pages["postings"],queries=pages["probes"],
                links=final["body_links"],fragments=final["fragments"],edges=data("routes")["edges"],
                formulas=final["assets"]["counts"]["formulas"],screenshots_changed=changed,
                max_return_error=offsets,material=widths["layout"]["totals"][0]["count"],
                inline_paragraphs=widths["inline"]["totals"][0]["count"],site_bytes=stage["site_bytes"],
                zip_local=final["downloads"]["site_zip_targets"],external=final["downloads"]["assets"],
                files={p.name:digest(p) for p in sorted(HERE.glob(NAME+"-*.json")) if p!=file("verified")})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable checks")
    result=audit()
    if sys.argv[1:]==["--write"]:
        write(file("verified"),result)
    else:
        assert not sys.argv[1:] and result==read(file("verified"))
    result.pop("files")
    print(result)
