"""Verify the reader delivery and guard the distinction between tied counts and identical hits."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

STEM = "ranked-documents"
ARCHIVE = "labs/latent-index/ranked-documents.zip"
PORTS = (4298, 4299)
LAB = ROOT / "labs/199-latent-index"
sys.path.insert(0, str(LAB))
from compare_rankings import DIMENSIONS, REPORT, collect, compare, summarize


def check_dataset(cache):
    recorded = read(REPORT)
    view = collect(recorded, cache)
    chart = ROOT / "docs/.vitepress/theme/data/ranked-documents.json"
    assert read(chart) == view
    totals = {}
    checks = 0
    for name, cases in view.items():
        results = recorded["collections"][name]["results"]
        totals[name] = {}
        for k in DIMENSIONS:
            totals[name][str(k)] = summarize(cases, k, 10)
            for depth in range(1, 11):
                rows = []
                for qid, case in enumerate(cases):
                    pair = compare(case, k, depth)
                    rows.append(pair)
                    left = set(pair["term_hits"])
                    right = set(pair["projected_hits"])
                    assert set(pair["kept"]) == left & right
                    assert set(pair["gained"]) == right - left
                    assert set(pair["lost"]) == left - right
                    for method, hits in [("term",left),(str(k),right)]:
                        record = results[method]["records"][qid]
                        assert len(hits) == sum(position <= depth for position in record["positive_ranks"])
                    checks += 1
                summary = summarize(cases, k, depth)
                assert summary["improved"] + summary["declined"] + summary["tied"] == len(rows)
                assert summary["slots"] == len(rows) * depth
                assert summary["tied_but_changed"] == sum(
                    len(row["gained"]) == len(row["lost"]) > 0 for row in rows
                )
    assert checks == 2600
    assert totals["MED"]["100"]["tied_but_changed"] == 5
    assert totals["CISI"]["100"]["tied_but_changed"] == 2
    return dict(checks=checks, reference_sha256=digest(REPORT), chart_sha256=digest(chart), top_ten=totals)


def verify(stage, cache):
    review = import_module("zip-checksums-review")
    review.STEM = STEM
    review.check(stage, PORTS)
    verified = read(review.receipt("verified"))
    downloads = read(review.receipt("downloads"))
    previous = read(HERE / "latent-index-downloads.json")
    by_path = {item["path"]:item for item in downloads["files"]}
    assert len(by_path) == previous["archives"] + 1 and not downloads["missing"]
    for item in previous["files"]:
        assert item == by_path[item["path"]], item["path"]
    assert by_path[ARCHIVE]["from_pages"] == ["zh-cn/labs/latent-index.html"]
    assert by_path[ARCHIVE]["sha256"] == digest(ROOT / "docs/public" / ARCHIVE)
    for name in ("test", "build", "assets", "search"):
        assert read(review.receipt(name))["commit"] == verified["content_commit"]
    audits = []
    for folder in (stage.parent / "normal", stage / "pages"):
        routes = import_module("context-routes").check(folder)
        panels = import_module("exercise-entries").audit(folder)
        assert not routes["missing"] and not panels["without_panels"]
        audits.append((routes, panels))
    assert audits[0] == audits[1]
    write(review.receipt("routes"), audits[0][0])
    write(review.receipt("entries"), audits[0][1])
    programs = read(review.receipt("programs"))
    assert not programs["missing"] and not programs["pages_without_matched_path"]
    entry, = [e for e in programs["entries"] if e["page"] == "labs/latent-index"]
    assert entry["programs"]["labs/199-latent-index/compare_rankings.py"]["locations"].keys() == {ARCHIVE}
    search = read(review.receipt("search"))
    assert search["identicalHitSets"] == search["total"] == 684
    ui_counts = {}
    for kind, port in zip(("normal","pages"), PORTS, strict=True):
        replay = read(review.receipt(kind+"-replay"))
        assert replay["reader_sha256"] == digest(HERE / "ranked-documents-reader.js")
        assert replay["site"] == f"http://127.0.0.1:{port}/llm-from-zero/"
        assert replay["replay"]["download_sha256"] == by_path[ARCHIVE]["sha256"]
        assert replay["replay"]["duplicate_and_range_rejected"]
        assert replay["replay"]["source_check"]["fresh_download_and_offline"] == digest(REPORT)
        assert replay["replay"]["source_check"]["changed_id_rejected"] == 1
        ui = replay["ui"]
        assert not ui["errors"] and [v["width"] for v in ui["visits"]] == [320,390,1280]
        ui_counts[kind] = sum(v["sweep"] for v in ui["visits"])
        assert ui_counts[kind] == 2600
    data = check_dataset(cache)
    data.update(sweeps=ui_counts, content_commit=verified["content_commit"],
                program_links=sum(len(item["programs"]) for item in programs["entries"]),
                archive_sha256=by_path[ARCHIVE]["sha256"])
    write(review.receipt("dataset"), data)
    print(ui_counts, programs["tracked_programs"], search["first16Identical"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    verify(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve(strict=True))
