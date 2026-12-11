"""Verify the two new entries, their delivered programs and the complete catalog in both builds."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import HERE, ROOT, read, write

STEM="answer-windows"
ZIP="labs/answer-windows/answer-windows.zip"


def check(stage):
    previous=read(HERE/"selection-steps-downloads.json")
    current=read(HERE/(STEM+"-downloads.json"))
    old={r["path"]:r for r in previous["files"]}
    now={r["path"]:r for r in current["files"]}
    assert set(now)==set(old)|{ZIP} and all(now[k]==v for k,v in old.items())
    assert now[ZIP]["from_pages"]==["zh-cn/labs/answer-windows.html"]
    record=read(HERE/"answer-windows-models.json")
    assert now[ZIP]["sha256"]==record["archive"]["sha256"]
    coverage=read(HERE/(STEM+"-programs.json"))
    assert coverage["pages"]==111 and not coverage["missing"] and not coverage["pages_without_matched_path"]
    new_lab=next(r for r in coverage["entries"] if r["page"]=="labs/answer-windows")
    assert all(ZIP in row["locations"] for row in new_lab["programs"].values())
    catalog={p["id"]:p for p in read(ROOT/"docs/.vitepress/theme/data/catalog.json")}
    assert catalog["lab-answer-windows"]["kind"]=="lab" and catalog["paper-bert"]["kind"]=="paper"
    assert "lab-answer-windows" in catalog["paper-bert"]["related"] and "paper-bert" in catalog["lab-answer-windows"]["related"]
    for entry in ('paper-bert', 'lab-answer-windows'):
        assert entry in catalog['model-bge']['related'] and 'model-bge' in catalog[entry]['related']
    results=[]
    checker=import_module("production-links-20261209")
    for folder in (stage.parent/"normal",stage/"pages"):
        checker.DIST=folder
        links=checker.check()
        assert not links["mismatches"] and not links["unresolved_body_targets"]
        results.append(dict(pages=links["page_count"],links=links["body_local_links"],fragments=links["local_fragments"]))
    assert results[0]==results[1] and results[0]["pages"]==len(catalog)==548
    for name in ("normal","pages"):
        check=read(HERE/f"{STEM}-{name}-replay.json")
        assert check["archive_sha256"]==now[ZIP]["sha256"] and check["heldout_requests"]==6000
    ui=read(HERE/(STEM+"-reader.json"))
    assert len(ui["visits"])==6 and not ui["errors"]
    return dict(commit=read(HERE/(STEM+"-stage.json"))["regular"],builds=results,zips=len(now),
                paper_pages=sum(p["kind"]=="paper" for p in catalog.values()),lab_pages=coverage["pages"],
                python_files=coverage["tracked_programs"],page_program_pairs=sum(len(r["programs"]) for r in coverage["entries"]),
                browser_widths=sorted({r["width"] for r in ui["visits"]}))


if __name__=="__main__":
    result=check(Path(sys.argv[1]))
    write(HERE/(STEM+"-verified.json"),result)
    print(result)
