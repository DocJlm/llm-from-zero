"""Attach actual static/build/browser evidence to the integrated chapter."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def identity(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    name = "research/application-tools-integration.json"
    record = read(name)
    for item in record["sources"]:
        assert identity(item["path"]) == item
    raw = (ROOT / "research/reading/application-tools-course-candidate.md").read_bytes()
    formal = re.sub(rb"<!-- .*?-->\r?\n\r?\n", b"", raw, count=1, flags=re.S)
    assert formal == (ROOT / "docs/zh-cn/course/15-applications/limited-tools.md").read_bytes()
    static = read("research/application-tools-formal-static-v1.json")
    browser = read("research/application-tools-browser.json")
    assert static["allPassed"] and browser["status"] == "passed_bounded_two_viewports"
    for item in browser["sources"]:
        assert identity(item["path"]) == item
    for item in browser["screenshots"]:
        assert item["personally_viewed"]
        assert identity(item["path"]) == {key: item[key] for key in ("path", "bytes", "sha256")}
    assert identity(browser["raw"]["path"]) == browser["raw"]
    build_log = (ROOT / "research/application-tools-build.log").read_text(encoding="utf-8")
    assert "Catalog: 215 articles, 7 navigation pages" in build_log
    assert "build complete in 198.50s." in build_log
    catalog = read("docs/.vitepress/theme/data/catalog.json")
    assert sum(page["kind"] != "navigation" for page in catalog) == 215
    assert sum(page["kind"] == "navigation" for page in catalog) == 7
    record.update({
        "status": "author_review_static_build_and_bounded_browser_passed",
        "static": identity("research/application-tools-formal-static-v1.json"),
        "catalog": {"articles": 215, "navigation": 7, "ids_related_prerequisite_graph": "passed",
                    "file": identity("docs/.vitepress/theme/data/catalog.json")},
        "build": {"command": "npm run build", "exit_code": 0, "seconds": 198.50,
                  "completion_chunk": "fb0f34", "log": identity("research/application-tools-build.log"),
                  "warning": "Existing chunk-size advisory only; no rebuild or source/style change during browser review."},
        "browser": {"report": identity("research/application-tools-browser.json"),
                    "review": identity("research/application-tools-browser-review.md"),
                    "calls": browser["calls"], "screenshots_viewed": 5,
                    "scope": browser["scope"]},
        "remaining": ["Independent review not performed; distinguish from author review.",
                      "Remaining full book, Datawhale/primary reading, final editorial and public online acceptance."],
        "next": "1505 traceable-index: application-index-intake-design.md; sources and Lab87 not yet completed.",
    })
    (ROOT / name).write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": record["status"], "articles": 215, "browser_calls": browser["calls"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
