"""Accept saved September 22 UI evidence on October 5; do not replay a closed browser."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = "/15-applications/traceable-index"


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def file_record(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def save_new(name, data):
    with (ROOT / name).open("xb") as stream:
        stream.write((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


calls = [json.loads(line) for line in (ROOT / "research/application-index-browser-calls.jsonl")
         .read_text(encoding="utf-8").splitlines()]
records = {row["label"]: row for row in calls}
assert len(records) == len(calls) == 189
assert all(row["exit_code"] == 0 for row in calls)


def value(label):
    current = records[label]["stdout"].strip()
    for _ in range(3):
        if not isinstance(current, str):
            break
        try:
            current = json.loads(current)
        except ValueError:
            break
    return current


static = load("research/application-index-formal-static-v1.json")
current_source = file_record("docs/zh-cn/course/15-applications/traceable-index.md")
assert static["allPassed"]
assert (static["bytes"], static["sha256"]) == (current_source["bytes"], current_source["sha256"])
integration = load("research/application-index-integration.json")
for source in integration["sources"]:
    assert source == file_record(source["path"])
candidate = (ROOT / "research/reading/application-index-course-candidate.md").read_bytes()
start = candidate.index("<!-- 制作状态：".encode("utf-8"))
stop = candidate.index(b"-->", start) + 3
suffix = b"\r\n\r\n" if candidate[stop:stop+4] == b"\r\n\r\n" else b"\n\n"
assert candidate[stop:stop+len(suffix)] == suffix
assert candidate[:start] + candidate[stop+len(suffix):] == (ROOT / current_source["path"]).read_bytes()

bootstrap = load("research/application-index-browser-start.json")
assert bootstrap["status"] == "cli_completed" and bootstrap["exit_code"] == 0
assert TARGET in bootstrap["stdout"] and not bootstrap["stderr"]
assert bootstrap["stdout"] == (ROOT / "research/application-index-browser-start.stdout").read_text(encoding="utf-8")
assert not (ROOT / "research/application-index-browser-start.stderr").read_bytes()
desktop, mobile = value("desktop_inventory"), value("mobile_inventory")
assert desktop["viewport"] == [1440, 1000] and mobile["viewport"] == [390, 844]
for state in [desktop, mobile, value("final_page_state")]:
    assert state["url"].split("#")[0].endswith(TARGET)
    assert state["rootWidth"] == state["rootScrollWidth"]
    assert state["mathCount"] == 18 and state["displayMath"] == 5
    assert not state["badMath"] and not state["mathErrors"] and not state["overlays"]
    assert len(state["answers"]) == 6 and all(row["open"] and row["textLength"] > 100 for row in state["answers"])
for phase in ["desktop", "mobile"]:
    for n in range(6):
        assert records[f"{phase}_answer_{n}_open"]["command"] == ["press", "Space"]
        assert value(f"{phase}_answer_{n}_focus")["focused"]
scrolls = {}
for phase, count in [("desktop", 8), ("mobile", 17)]:
    name = f"research/application-index-scroll-{phase}.json"
    result = load(name)
    assert result["url"].split("#")[0].endswith(TARGET)
    assert not result["root_overflow"] and result["all_moved"]
    assert len(result["containers"]) == count
    for row in result["containers"]:
        index = row["index"]
        assert row["before"] == value(f"{phase}_wide_{index}_focus")
        assert row["after"] == value(f"{phase}_wide_{index}_measure")
        assert records[f"{phase}_wide_{index}_arrow"]["command"] == ["press", "ArrowRight"]
        assert row["before"]["focused"] and row["after"]["left"] > row["before"]["left"]
    scrolls[phase] = {"count": count, "evidence": file_record(name)}
pasted = records["pasted_value"]["stdout"].rstrip("\r\n")
expected = (ROOT / "labs/87-traceable-index/location.schema.json").read_text(encoding="utf-8").rstrip("\n")
assert pasted == value("schema_button_focus")["text"] == expected and len(pasted) == 1338
assert value("schema_button_focus")["focused"]
assert records["schema_copy_keyboard"]["command"] == ["press", "Enter"]
assert records["native_paste"]["command"] == ["press", "Control+V"]
favorite = value("favorite_after_reload")
assert favorite["favorites"] == ["course-traceable-index"] and "已收藏" in favorite["favoriteButtons"]
before, after = value("bookmark_before_reload"), value("bookmark_after_reload")
assert before["scrollY"] == after["scrollY"] == before["bookmark"]["scrollY"] == after["bookmark"]["scrollY"] == 1300
assert not before["hash"] and not after["hash"] and not after["favorites"]
assert "收藏本篇" in after["favoriteButtons"]
assert 'option "把资料做成能更新、能追溯的索引" [selected, ref=e5]' in value("search_results_snapshot")
assert records["search_result_click"]["command"] == ["click", "@e5"]
assert value("search_result_url").split("#")[0].endswith(TARGET)
assert value("previous_link_focus")["focused"] and value("related_link_focus")["focused"]
assert value("previous_chapter_url").endswith("/15-applications/limited-tools")
assert value("returned_chapter_url").endswith(TARGET)
assert value("home_url").endswith("/llm-from-zero/") and "从第一行代码" in value("home_heading")
assert value("home_return_url").endswith(TARGET)
assert not value("final_errors") and not value("final_console")
assert "closed" in value("review_session_closed").lower()
images = ["desktop-top", "desktop-answer", "mobile-top", "mobile-table", "mobile-formula"]
report = {
    "status": "passed_bounded_two_viewports",
    "performed_date": "2026-09-22", "evidence_accepted_date": "2026-10-05",
    "scope": "Historical local production preview of 1505 with actual 1504 related/pager and home roundtrips. Source hashes rechecked at acceptance; no October 5 browser rerun or public-site claim.",
    "review_type": "author_UI_review", "independent_review": "not_performed",
    "sources": [current_source, file_record("docs/zh-cn/course/15-applications/limited-tools.md")],
    "viewports": [desktop["viewport"], mobile["viewport"]],
    "math": {"count": 18, "display": 5, "positive_dimensions": True, "errors": 0},
    "six_solutions_keyboard_opened_at_both_widths": True, "scrolls": scrolls,
    "copy": {"characters": 1338, "exact_dom_source_match": True,
             "method": "Observed copy button focused, native Enter; separate blank textarea, native Ctrl+V; temporary tab closed."},
    "favorite_survives_reload_and_cleanup": True, "reading_scrollY_before_after_reload": [1300, 1300],
    "full_title_search_and_real_result_click": True, "previous_and_related_roundtrip": True, "home_roundtrip": True,
    "page_errors": [], "console_errors": [], "recorded_session_closed": True,
    "driver_calls": len(calls), "bootstrap_calls": 1,
    "raw": file_record("research/application-index-browser-calls.jsonl"),
    "bootstrap": file_record("research/application-index-browser-start.json"),
    "screenshots": [{**file_record(f"research/screenshots/application-index-{name}.png"),
                     "personally_viewed_on": "2026-09-22"} for name in images],
    "retained_failed_actions": [],
    "limits_and_diagnostics": [
        "Original full snapshots exceeded tool display budgets; complete stdout is preserved in JSONL. Later driver printing was narrowed without altering UI or raw records.",
        "Bootstrap uses file output handles, completed in about three seconds; prior chapter's pipe collector delay was not repeated.",
        "Two Chromium viewport sizes are not real-device, cross-browser, screen-reader or whole-book acceptance.",
        "No reader-facing source/style changes or rebuild were required during UI review.",
    ],
}
save_new("research/application-index-browser.json", report)
build_log = (ROOT / "research/application-index-build.log").read_text(encoding="utf-8")
assert "build complete in 139.61s." in build_log
assert "Catalog: 216 articles, 7 navigation pages" in build_log
catalog = load("docs/.vitepress/theme/data/catalog.json")
assert sum(row["kind"] == "navigation" for row in catalog) == 7
assert sum(row["kind"] != "navigation" for row in catalog) == 216
integration.update({
    "status": "author_review_static_build_and_bounded_browser_passed",
    "evidence_accepted_date": "2026-10-05",
    "static": file_record("research/application-index-formal-static-v1.json"),
    "catalog": {"articles": 216, "navigation": 7, "ids_related_prerequisite_graph": "passed",
                "file": file_record("docs/.vitepress/theme/data/catalog.json")},
    "build": {"performed_date": "2026-09-22", "command": "npm run build", "exit_code": 0,
              "seconds": 139.61, "completion_chunk": "6275c4",
              "log": file_record("research/application-index-build.log"), "warning": "Existing chunk-size advisory only."},
    "browser": {"report": file_record("research/application-index-browser.json"),
                "review": file_record("research/application-index-browser-review.md"),
                "driver_calls": len(calls), "bootstrap_calls": 1, "screenshots_viewed": 5},
    "remaining": ["Independent/final review not performed; keep separate from author review.",
                  "Remaining full book, Datawhale/primary reading and public online acceptance."],
    "next": "1506: 先做一个不用神经网络的检索器; source reading and Lab88 design to begin.",
})
(ROOT / "research/application-index-integration.json").write_bytes(
    (json.dumps(integration, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"status": report["status"], "driver_calls": len(calls), "scroll_containers": [8, 17],
                  "source_sha256": current_source["sha256"], "acceptance_date": "2026-10-05"}, ensure_ascii=False))
