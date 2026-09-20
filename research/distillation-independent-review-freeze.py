"""Freeze only the independent review and record exact direct reading scopes."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / "research/reading"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def item(path, scope=None):
    file = ROOT / path
    out = {"path": path, "bytes": file.stat().st_size, "sha256": sha(file)}
    if scope is not None:
        out["actual_scope"] = scope
    return out


def main():
    author_freeze = READING / "distillation-primary-freeze.json"
    assert sha(author_freeze) == "7a9518c501dbe05386157da43a2f5dc6a7424673402a23e41ada87993c8e02e5"
    author = json.loads(author_freeze.read_text(encoding="utf-8"))
    for record in author["products"] + author["sources_acquired_not_all_fully_read"]:
        assert sha(ROOT / record["path"]) == record["sha256"], record["path"]
    report = json.loads((READING / "distillation-independent-review-results-final.json").read_text(encoding="utf-8"))
    protocol = json.loads((READING / "distillation-independent-review-protocol.json").read_text(encoding="utf-8"))
    assert report["passed"] and report["check_count"] == 89 and protocol["passed"]
    assert report["script_sha256"] == sha(ROOT / "research/distillation-independent-review-check.py")
    products = [
        "research/distillation-independent-review-check.py",
        "research/distillation-independent-review-check-initial.py",
        "research/distillation-independent-review-protocol.py",
        "research/distillation-independent-review-freeze.py",
        "research/reading/distillation-independent-review-plan.md",
        "research/reading/distillation-independent-review-notes.md",
        "research/reading/distillation-independent-review-handoff.md",
        "research/reading/distillation-independent-review-results.json",
        "research/reading/distillation-independent-review-results-final.json",
        "research/reading/distillation-independent-review-protocol.json",
    ]
    consulted = []
    for suffix in ["hinton", "sequence-level", "gkd", "implementation", "handoff"]:
        consulted.append(item(f"research/reading/distillation-primary-{suffix}.md",
                              "Full colleague note read; does not count as personal full-paper reading"))
    for suffix in ["arithmetic", "jsd-detach", "source-probe"]:
        consulted.append(item(f"research/distillation-primary-{suffix}.py", "Full script read; not imported or executed"))
    for suffix in ["mechanism-design", "arithmetic", "jsd-detach"]:
        consulted.append(item(f"research/reading/distillation-primary-{suffix}.json",
                              "Fixture/results checked for adopted fields; no new author-script execution"))
    consulted.append(item("research/reading/distillation-primary-freeze.json",
                          "Schema and declared scope inspected; all 22 products and 101 source-object SHA verified programmatically"))
    direct = []
    for folder, text_pages, image_pages, suffix in [
        ("hinton-v1", [2,3], [3], ""),
        ("sequence-level-acl2016", [3,4], [3,4], "-plain"),
        ("gkd-v3", [3,4,5], [3,4], ""),
    ]:
        base = f".references/distillation-primary/{folder}"
        direct.append(item(base + "/source.pdf", "PDF identity checked; only separately listed pages directly read in this review"))
        for page in text_pages:
            direct.append(item(f"{base}/page-{page:03d}{suffix}.txt", f"Full extracted text of physical page {page}"))
        for page in image_pages:
            direct.append(item(f"{base}/page-{page:03d}.png", f"Full rendered physical page {page} actually viewed"))
    sourcebase = ".references/distillation-primary/trl/9000c02b494388d9028bfcc94f1aa7962803a104/trl/trainer/"
    direct += [
        item(sourcebase+"gkd_trainer.py", "Directly read lines 71-439 inclusive, not lines 1-70; no execution"),
        item(sourcebase+"gkd_config.py", "Directly read all 112 lines; no execution"),
        item(sourcebase+"utils.py", "Directly read lines 78-174 inclusive: complete DataCollatorForChatML only"),
    ]
    frozen = {
        "schema": "distillation-independent-review-freeze-v1",
        "date": "2026-09-20",
        "status": "independent_review_complete_frozen",
        "products": [item(path) for path in products],
        "collaborative_inputs": consulted,
        "direct_primary_sources_and_reading_scope": direct,
        "actual_direct_scope": {"full_text_pages": 7, "full_page_images": 5, "trainer_lines": [71,439],
                                "config_full_lines": 112, "collator_lines": [78,174]},
        "author_package_unchanged": {"products": 22, "acquired_objects": 101, "freeze_sha256": sha(author_freeze)},
        "checks": {"math_subchecks": 89, "max_recorded_error": max(c.get("max_absolute_error", 0.) for c in report["checks"]),
                   "alternate_cwd_full_json_equal": True, "default_no_files": True, "refuse_overwrite": True},
        "limits": ["No model training, sampling, weights, GPU, APIs, source imports or TRL end-to-end execution",
                   "No repeated full-paper claim; no new modern-blog reading",
                   "No docs/labs/author package modifications, Git or deployment",
                   "1008 author's reported adoption is coordination, not independent acceptance of Lab56"],
    }
    output = READING / "distillation-independent-review-freeze.json"
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(frozen, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"path": output.relative_to(ROOT).as_posix(), "sha256": sha(output), "products": len(products),
                      "direct_source_objects": len(direct), "collaborative_inputs": len(consulted)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
