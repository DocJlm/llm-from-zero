"""Accept author-reviewed1511 into the local site; never publish or deploy."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]


def identity(path):
    path = ROOT / path if isinstance(path, str) else path
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def read(path):
    return json.loads((ROOT / path).read_bytes())


def save(path, value):
    with (ROOT / path).open("xb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def main():
    candidate = "research/reading/application-agent-control-course-candidate.md"
    formal = "docs/zh-cn/course/15-applications/agent-control-loop.md"
    previous = "docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md"
    static_path = "research/application-agent-control-static-v3.json"
    static = read(static_path)
    current = identity(candidate)
    assert static["allPassed"] and all(current[k] == static[k] for k in ("bytes", "sha256"))
    assert static["sections"] == list(range(1, 9)) and static["solutions"] == 6
    assert not (ROOT / formal).exists()
    assert (ROOT / "research/reading/application-agent-control-course-author-review.md").is_file()
    checks = read("research/application-agent-control-chapter-checks.json")
    assert checks["all_passed"] and not checks["model_execution"]
    body = (ROOT / candidate).read_bytes().decode("utf-8")
    reader = re.findall(r"^```python\n([\s\S]*?)^```", body, re.MULTILINE)[0]
    assert hashlib.sha256(reader.encode("utf-8")).hexdigest() == checks["reader"]["code_sha256"]
    cleaned, count = re.subn(r"<!-- 维护状态：[^\r\n]* -->\r?\n\r?\n", "", body)
    assert count == 1
    (ROOT / formal).write_bytes(cleaned.encode("utf-8"))
    before = identity(previous)
    raw_previous = (ROOT / previous).read_bytes()
    newline = b"\r\n" if b"\r\n" in raw_previous else b"\n"
    anchor = b"related:" + newline
    assert raw_previous.count(anchor) == 1 and b"  - course-agent-control-loop" not in raw_previous
    (ROOT / previous).write_bytes(raw_previous.replace(anchor, anchor + b"  - course-agent-control-loop" + newline, 1))
    readme = ROOT / "README.md"
    old = "已集成 221 篇内容页和 7 个导航页".encode("utf-8")
    new = "已集成 222 篇内容页和 7 个导航页".encode("utf-8")
    raw_readme = readme.read_bytes()
    assert raw_readme.count(old) == 1
    readme.write_bytes(raw_readme.replace(old, new, 1))
    source_files = []
    source_identities = []
    for name in ["source", "code", "datawhale"]:
        ledger_path = f"research/reading/application-agent-control-{name}-ledger.json"
        ledger = read(ledger_path)
        source_files.append(identity(ledger_path))
        source_files.append(identity(ledger["notes"]["path"]))
        for entry in ledger["entries"]:
            actual = identity(entry["path"])
            assert actual["sha256"] == entry["sha256"]
            source_identities.append({**actual, "reading_status": entry["status"], "scope": entry["scope"]})
    acceptance = {
        "date": datetime.now(timezone.utc).isoformat(),
        "status": "formal_author_review_static_ready_build_browser_pending",
        "chapter": identity(candidate), "formal": identity(formal),
        "author_review": identity("research/reading/application-agent-control-course-author-review.md"),
        "static": identity(static_path),
        "chapter_checks": identity("research/application-agent-control-chapter-checks.json"),
        "chapter_check_scope": "Saved-result reader and two new in-memory budget variants checked; afterwards only candidate maintenance comment changed.",
        "lab_validation": identity("research/application-agent-control-lab-validation.json"),
        "lab_report": identity("labs/93-agent-control/results/reference-v1/report.json"),
        "source_records": source_files, "source_identities_checked": source_identities,
        "independent_review": "not_performed", "model_execution": False,
        "new_primary_reading": False, "publication": "private_backup_only",
        "browser_status": "pending; includes new Mermaid SVG and source fallback",
        "remaining": ["production build", "bounded desktop/mobile reader checks",
                      "independent/final review", "remaining complete-book scope and public/online acceptance"],
    }
    save("research/application-agent-control-source-acceptance.json", acceptance)
    integration = {
        "date": acceptance["date"], "status": "formal_added_author_review_static_ready_build_browser_pending",
        "independent_review": "not_performed", "publication": "private_backup_only",
        "candidate_to_formal": "Only maintenance comment and following blank line removed; reader bytes preserved.",
        "sources": [identity(candidate), identity(formal), identity(previous),
                    identity("research/reading/application-agent-control-course-author-review.md")],
        "previous_page_before": before,
        "previous_page_change": "One related ID only; old1510 whole-file acceptance predates this backlink.",
        "catalog_expected": {"articles": 222, "navigation": 7},
        "reader_story": "Find1511 through search/navigation; read58 formulas/13display expressions, tables and six answers; inspect Mermaid SVG and source, use wide-content keyboard scrolling, copy Python, persist bookmark/progress, navigate1510/home.",
        "build": "pending", "browser": "pending",
        "remaining": ["independent/final review", "remaining full-book content/reading/labs",
                      "complete-edition public repository/Pages and online acceptance"],
    }
    save("research/application-agent-control-integration.json", integration)
    print(json.dumps({"formal": identity(formal), "previous_before": before,
                      "previous_after": identity(previous), "source_objects": len(source_identities),
                      "build": "pending", "browser": "pending"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
