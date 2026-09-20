"""Freeze a chapter-only revision while verifying the original experiment package."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / "research/reading"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    original_freeze = READING / "dpo-lab-freeze.json"
    assert sha(original_freeze) == "605c28acddd9f44d44bc272562d81579d3accf8dd5a242ffe0949b77f1d4386f"
    old = json.loads(original_freeze.read_text(encoding="utf-8"))
    mapping = {"research/reading/dpo-drafts/direct-preference-optimization.md":
               "research/reading/dpo-lab-chapter-author-v1.md"}
    verified = []
    for record in old["files"] + old["readonly_dependencies"]:
        path = mapping.get(record["path"], record["path"])
        assert sha(ROOT / path) == record["sha256"], path
        verified.append({"original_path": record["path"], "verified_at": path, "sha256": record["sha256"]})
    review = READING / "dpo-chapter-review-freeze.json"
    assert sha(review) == "1f1a4b5a72d7e67dfc390b79932abd753b629caf7de6100ac6960a5febe5b4e3"
    changes = json.loads((READING / "dpo-lab-chapter-revision-changes.json").read_text(encoding="utf-8"))
    content = json.loads((READING / "dpo-lab-chapter-revision-content.json").read_text(encoding="utf-8"))
    math = json.loads((READING / "dpo-lab-chapter-revision-math.json").read_text(encoding="utf-8"))
    assert changes["revised_sha256"] == content["draft_sha256"] == sha(ROOT / changes["revised_draft"])
    assert content["status"] == math["status"] == "passed"
    assert len(content["python_blocks"]) == 3 and len(content["internal_links"]) == 4
    assert math["display"] == 20 and math["inline"] == 93
    names = [
        "research/reading/dpo-drafts/direct-preference-optimization.md",
        "research/reading/dpo-lab-chapter-author-v1.md",
        "research/reading/dpo-lab-chapter-revision-changes.json",
        "research/reading/dpo-lab-chapter-revision-content.json",
        "research/reading/dpo-lab-chapter-revision-math.json",
        "research/reading/dpo-lab-chapter-revision.md",
        "research/dpo-lab-revise-chapter.py",
        "research/dpo-lab-freeze-chapter-revision.py",
    ]
    report = {
        "date": "2026-09-20",
        "status": "six_review_items_revised_author_rechecked_pending_root_integration_and_browser_acceptance",
        "files": [{"path": name, "bytes": (ROOT / name).stat().st_size, "sha256": sha(ROOT / name)} for name in names],
        "prior_freeze": {"path": original_freeze.relative_to(ROOT).as_posix(), "sha256": sha(original_freeze)},
        "editor_review_freeze": {"path": review.relative_to(ROOT).as_posix(), "sha256": sha(review)},
        "prior_files_and_dependencies_verified": verified,
        "original_draft_archive_mapping": mapping,
        "new_checks": {"executed_python_blocks": 3, "internal_links": 4, "display_math": 20, "inline_math": 93,
                       "semantic_review": "Author reviewed six changes and surrounding paragraphs; answers unchanged from independently reviewed original."},
        "unchanged_formal_report": {"path": old["formal_report"], "sha256": old["formal_report_sha256"]},
        "not_repeated": ["model update", "840-parameter differences", "root independent algorithm checks", "website and browser acceptance"],
    }
    output = READING / "dpo-lab-chapter-revision-freeze.json"
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"path": output.relative_to(ROOT).as_posix(), "sha256": sha(output), "files": len(names), "original_identities_verified": len(verified)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
