"""Verify the current site and both downloads against the previous private rehearsal."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import HERE, read, write

STEM = "selection-steps"


def audit(stage):
    old = read(HERE/"multimodal-plans-downloads.json")
    new = read(HERE/(STEM+"-downloads.json"))
    previous = {r["path"]:r for r in old["files"]}
    current = {r["path"]:r for r in new["files"]}
    observed = "labs/checkpoint-selection/checkpoint-selection.zip"
    supplement = "labs/multimodal-plan-inputs/multimodal-plan-inputs.zip"
    assert set(current) == set(previous) | {observed}
    assert current[observed]["from_pages"] == ["zh-cn/labs/unified-multimodal.html"]
    assert {key for key,row in previous.items() if current[key]!=row} == {supplement}
    assert previous[supplement]["from_pages"] == current[supplement]["from_pages"]
    assert current[supplement]["sha256"] == read(HERE/"selection-steps-archive.json")["sha256"]
    assert current[observed]["sha256"] == read(HERE/"selection-steps-observed-archive.json")["sha256"]
    script_coverage = read(HERE/(STEM+"-programs.json"))
    assert script_coverage["pages"]==110 and not script_coverage["missing"] and not script_coverage["pages_without_matched_path"]
    counts = []
    for folder in [stage.parent/"normal",stage/"pages"]:
        checker = import_module("production-links-20261209")
        checker.DIST = folder
        result = checker.check()
        assert not result["mismatches"] and not result["unresolved_body_targets"]
        counts.append(dict(pages=result["page_count"],body_links=result["body_local_links"],fragments=result["local_fragments"]))
    assert counts[0] == counts[1]
    for label in ("normal","pages"):
        run = read(HERE/f"{STEM}-{label}-replay.json")
        assert run["real_chosen"] == 1800 and run["real_requests"] == 6720 and run["zip_sha256"] == current[observed]["sha256"]
        supplement_receipt = read(HERE/f"{STEM}-{label}-plans.json")
        assert supplement_receipt["archive_sha256"] == current[supplement]["sha256"]
    browser = read(HERE/(STEM+"-reader.json"))
    assert len(browser["visits"]) == 6 and not browser["errors"]
    return dict(commit=read(HERE/(STEM+"-stage.json"))["regular"],builds=counts,downloadable_zips=len(current),
                previous_zips=len(previous),updated=[supplement],added=[observed],lab_pages=script_coverage["pages"],
                matched_python_files=script_coverage["tracked_programs"],matched_page_file_pairs=sum(len(r["programs"]) for r in script_coverage["entries"]),
                browser_widths=sorted({v["width"] for v in browser["visits"]}))


if __name__ == "__main__":
    report = audit(Path(sys.argv[1]))
    write(HERE/(STEM+"-verified.json"),report)
    print(report)
