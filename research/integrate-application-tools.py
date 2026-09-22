"""Integrate the reviewed candidate, preserving all reader-facing bytes."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def identity(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    source = ROOT / "research/reading/application-tools-course-candidate.md"
    target = ROOT / "docs/zh-cn/course/15-applications/limited-tools.md"
    raw = source.read_bytes()
    comments = re.findall(rb"<!-- .*?-->\r?\n\r?\n", raw, re.S)
    assert len(comments) == 1 and "制作状态".encode() in comments[0]
    formal = raw.replace(comments[0], b"", 1)
    with target.open("xb") as stream:
        stream.write(formal)
    previous = ROOT / "docs/zh-cn/course/15-applications/structured-output.md"
    old = previous.read_bytes()
    newline = b"\r\n" if b"\r\n" in old else b"\n"
    assert b"  - course-limited-tools" not in old
    marker = b"related:" + newline
    assert old.count(marker) == 1
    previous.write_bytes(old.replace(marker, marker + b"  - course-limited-tools" + newline, 1))
    readme = ROOT / "README.md"
    readme_raw = readme.read_bytes()
    marker = "214 篇内容页".encode()
    assert readme_raw.count(marker) == 1
    readme.write_bytes(readme_raw.replace(marker, "215 篇内容页".encode(), 1))
    checker = (ROOT / "research/check-application-tools-complete.mjs").read_text(encoding="utf-8")
    checker = checker.replace(
        "const file = 'research/reading/application-tools-course-candidate.md';",
        "const file = 'docs/zh-cn/course/15-applications/limited-tools.md';", 1)
    checker = checker.replace(
        "assert(!byId.has(data.id), 'Candidate should not already be integrated');",
        "assert.equal(byId.get(data.id)?.link, '/zh-cn/course/15-applications/limited-tools');", 1)
    checker = checker.replace(
        "Complete candidate static checks and saved-evidence alignment only; not editorial or independent review, integration, production build or browser verification.",
        "Formal chapter static checks and saved-evidence alignment; author review recorded separately. No independent review, production build or browser verification implied.", 1)
    with (ROOT / "research/check-application-tools-formal.mjs").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(checker)
    report = {
        "status": "author_reviewed_integrated_pending_build_and_browser",
        "date": "2026-09-22", "review_type": "author_second_pass",
        "independent_review": "not_performed",
        "candidate_to_formal": "Exact bytes after removing the one maintenance comment and following empty line.",
        "sources": [identity(name) for name in (
            "research/reading/application-tools-course-candidate.md",
            "docs/zh-cn/course/15-applications/limited-tools.md",
            "docs/zh-cn/course/15-applications/structured-output.md",
            "research/reading/application-tools-course-editorial-review.md")],
        "previous_page_change": "related metadata only; old 1503 file hash predates this link",
        "catalog_expected": {"articles": 215, "navigation": 7},
        "lab": "Existing six-group test and reference-v1 retained; no code/input edits or rerun.",
        "publication": "private_backup_only",
        "remaining": ["formal static", "production build", "bounded browser", "independent review",
                      "rest of full book/reading and final public acceptance"],
    }
    with (ROOT / "research/application-tools-integration.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
