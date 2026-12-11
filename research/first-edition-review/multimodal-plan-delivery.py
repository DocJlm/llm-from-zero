"""Check both reader builds, pre-existing archives and the formerly absent program paths."""
from importlib import import_module
from hashlib import sha256
from pathlib import Path
import sys
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, read, write

STEM = "multimodal-plans"
links = import_module("model-family-delivery")
ZIP = "labs/multimodal-plan-inputs/multimodal-plan-inputs.zip"


def verify(stage):
    catalog = read(ROOT / "docs/.vitepress/theme/data/catalog.json")
    baseline = read(HERE / "family-downloads-downloads.json")
    current = read(HERE / (STEM+"-downloads.json"))
    rows = {row["path"]:row for row in current["files"]}
    assert all(rows[row["path"]] == row for row in baseline["files"])
    assert set(rows) - {row["path"] for row in baseline["files"]} == {ZIP}
    prior = read(HERE / "family-downloads-programs.json")
    now = read(HERE / (STEM+"-programs.json"))
    targets = set(prior["missing"])
    assert len(targets) == 3 and sum(map(len, prior["missing"].values())) == 7
    target_html = {"zh-cn/"+slug+".html" for slug in targets}
    assert set(rows[ZIP]["from_pages"]) == target_html
    assert not now["pages_without_matched_path"] and not now["missing"]
    articles = {v["page"]:v for v in now["entries"]}
    for slug, missing in prior["missing"].items():
        for path in missing:
            assert articles[slug]["programs"][path]["locations"][ZIP]
    builds = []
    family_path = "labs/model-family-experiments/model-family-experiments.zip"
    family_pages = set(rows[family_path]["from_pages"])
    assert len(family_pages) == 16
    for label, folder, port in [("normal", stage.parent/"normal", 4284), ("pages", stage/"pages", 4285)]:
        covered = []
        for page in (v for v in catalog if v["kind"]=="lab"):
            path = "zh-cn/"+page["slug"]+".html"
            hrefs = links.Links(folder/path).hrefs
            assert any(h.endswith(".zip") for h in hrefs)
            if path in target_html:
                assert links.BASE+ZIP in hrefs
            if path in family_pages:
                assert links.BASE+family_path in hrefs
            covered.append(path)
        with urlopen(f"http://127.0.0.1:{port}"+links.BASE+family_path, timeout=30) as stream:
            family_sha = sha256(stream.read()).hexdigest()
        assert family_sha == rows[family_path]["sha256"] == read(HERE/"model-family-archive.json")["sha256"]
        checker = import_module("production-links-20261209")
        checker.DIST = folder
        result = checker.check()
        assert not result["unresolved_body_targets"] and not result["mismatches"]
        builds.append(dict(kind=label, lab_pages_with_zip=len(covered), pages=result["page_count"],
                           body_links=result["body_local_links"], fragments=result["local_fragments"],
                           model_family_links=len(family_pages), model_family_sha256=family_sha))
    source = read(HERE / (STEM+"-stage.json"))
    return dict(commit=source["regular"], direct_archives=len(rows), lab_pages=now["pages"],
                unique_programs=now["tracked_programs"], page_program_pairs=sum(len(v["programs"]) for v in now["entries"]),
                missing=now["missing"], resolved=prior["missing"], builds=builds)


if __name__ == "__main__":
    report = verify(Path(sys.argv[1]).resolve())
    write(HERE / (STEM+"-coverage.json"), report)
    print(report["direct_archives"], report["unique_programs"], report["page_program_pairs"], report["builds"])
