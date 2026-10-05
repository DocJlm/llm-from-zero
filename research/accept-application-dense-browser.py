"""Bind current 1507 bytes to the recorded bounded live browser evidence."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TARGET = "/15-applications/retrieval-vectors"
TITLE = "怎样把问题和段落变成可比较的向量"


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def record(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def save(name, value, new=True):
    with (ROOT / name).open("xb" if new else "wb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


calls = [json.loads(line) for line in (ROOT / "research/application-dense-browser-calls.jsonl").read_text(encoding="utf-8").splitlines()]
by_label = {row["label"]: row for row in calls}
assert len(by_label) == len(calls)
assert all(row["exit_code"] == 0 and not row["stderr"] for row in calls)


def value(label):
    decoded = by_label[label]["stdout"]
    for _ in range(2):
        if not isinstance(decoded, str):
            break
        try:
            decoded = json.loads(decoded)
        except ValueError:
            break
    return decoded


def command(label, expected):
    assert by_label[label]["command"] == expected, label


static = read("research/application-dense-static-formal.json")
formal = record(static["file"])
assert static["allPassed"] and formal["sha256"] == static["sha256"] and formal["bytes"] == static["bytes"]
assert static["formulas"] == static["displayFormulas"] == 35
build = read("research/application-dense-build.json")
assert build["exit_code"] == 0 and build["log"] == record(build["log"]["path"])
build_log = (ROOT / build["log"]["path"]).read_text(encoding="utf-8")
assert "Catalog: 218 articles, 7 navigation pages; ids, related pages and prerequisite graph checked." in build_log
assert "build complete in 148.33s." in build_log
catalog = read("docs/.vitepress/theme/data/catalog.json")
assert len(catalog) == 225
assert sum(p.get("kind") == "navigation" for p in catalog) == 7
assert sum(p["id"] == "course-retrieval-vectors" for p in catalog) == 1
integration = read("research/application-dense-integration.json")
for source in integration["sources"]:
    assert source == record(source["path"])
previous = (ROOT / "docs/zh-cn/course/15-applications/lexical-retrieval.md").read_bytes()
removed = previous.replace(b"  - course-retrieval-vectors\r\n", b"", 1)
if removed == previous:
    removed = previous.replace(b"  - course-retrieval-vectors\n", b"", 1)
assert hashlib.sha256(removed).hexdigest() == integration["previous_page_before"]["sha256"]
bootstrap = read("research/application-dense-browser-start.json")
assert bootstrap["status"] == "cli_completed" and bootstrap["exit_code"] == 0 and not bootstrap["stderr"]
assert TARGET in bootstrap["stdout"]
assert read("research/application-dense-preview-gutcheck.json")["passed"]

viewports = []
for phase, dimensions, count in [("desktop", [1440, 1000], 2), ("mobile", [390, 844], 23)]:
    inv = value(phase + "_inventory")
    assert inv["viewport"] == dimensions and inv["url"].split("#")[0].endswith(TARGET)
    assert inv["mathCount"] == inv["displayMath"] == 35
    assert not inv["badMath"] and not inv["mathErrors"] and not inv["overlays"]
    assert inv["rootWidth"] == inv["rootScrollWidth"]
    assert len(inv["answers"]) == 6 and all(row["open"] for row in inv["answers"])
    for i in range(6):
        assert value(f"{phase}_answer_{i}_focus")["focused"]
        command(f"{phase}_answer_{i}_open", ["press", "Space"])
    scroll_path = f"research/application-dense-scroll-{phase}.json"
    scroll = read(scroll_path)
    assert scroll["viewport"] == dimensions and scroll["all_moved"] and not scroll["root_overflow"]
    assert len(scroll["containers"]) == count == len(inv["wide"])
    assert {r["index"] for r in scroll["containers"]} == {r["index"] for r in inv["wide"]}
    for row in scroll["containers"]:
        prefix = f'{phase}_wide_{row["index"]}'
        command(prefix + "_arrow", ["press", "ArrowRight"])
        before, after = value(prefix + "_focus"), value(prefix + "_measure")
        assert row["before"] == before and row["after"] == after
        assert before["focused"] and after["focused"] and after["left"] > before["left"]
    viewports.append({"viewport": dimensions, "root_overflow": False, "math": 35, "display_math": 35,
                      "six_answers_opened_by_keyboard": True, "wide_containers_moved": count,
                      "scroll_evidence": record(scroll_path)})

focused = value("record_button_focus")
assert focused["focused"] and value("paste_probe")["focused"]
command("record_copy_keyboard", ["press", "Enter"])
command("native_paste", ["press", "Control+V"])
pasted = by_label["pasted_value"]["stdout"].rstrip("\r\n")
source = (ROOT / formal["path"]).read_text(encoding="utf-8")
expected = re.search(r"<!-- actual-evidence:main_projection -->\s+```json\n([\s\S]*?)\n```", source).group(1)
assert pasted == expected == focused["text"]
assert json.loads(pasted) == read("research/reading/application-dense-chapter-evidence.json")["main_projection"]
assert value("after_copy_url").strip().endswith(TARGET)
favorite = value("favorite_after_reload")
assert favorite["favorites"] == ["course-retrieval-vectors"] and "已收藏" in favorite["favoriteButtons"]
command("favorite_click", ["find", "role", "button", "click", "--name", "收藏本篇"])
command("favorite_cleanup", ["find", "role", "button", "click", "--name", "已收藏"])
before, after = value("bookmark_before_reload"), value("bookmark_after_reload")
assert before["scrollY"] == after["scrollY"] == before["bookmark"]["scrollY"] == after["bookmark"]["scrollY"] == 1300
assert not after["favorites"] and not before["hash"] and not after["hash"]
command("bookmark_reload", ["reload"])
assert f'option "{TITLE}"' not in value("search_results_snapshot")
search = value("search_resume_snapshot")
ref = re.search(r'option "' + re.escape(TITLE) + r'" \[.*?ref=(e\d+)\]', search).group(1)
command("search_result_click", ["click", "@" + ref])
assert value("search_result_url").strip().split("#")[0].endswith(TARGET)
assert value("previous_chapter_url").strip().endswith("/15-applications/lexical-retrieval")
assert value("returned_chapter_url").strip().endswith(TARGET)
for label in ["footer_previous", "footer_related"]:
    assert value(label + "_focus")["inFooter"] and value(label + "_focus")["focused"]
    command(label + "_enter", ["press", "Enter"])
assert value("footer_previous_url").strip().endswith("/15-applications/lexical-retrieval")
assert value("footer_related_url").strip().endswith(TARGET)
assert value("home_url").strip().endswith("/llm-from-zero/")
assert "从第一行代码" in value("home_heading")
assert value("home_return_url").strip().endswith(TARGET)
assert value("home_link_focus")["focused"]
command("home_link_enter", ["press", "Enter"])
command("home_back", ["back"])
for label in ["initial_errors", "initial_console", "search_settled_errors", "final_errors", "final_console"]:
    assert not value(label), label
final = value("final_page_state")
assert final["url"].endswith(TARGET) and final["rootWidth"] == final["rootScrollWidth"]
assert not final["badMath"] and not final["mathErrors"] and not final["overlays"]
assert all(row["open"] for row in final["answers"]) and final["mathCount"] == 35
command("review_session_closed", ["close"])
assert value("review_session_closed")
screenshots = [record("research/screenshots/application-dense-" + name + ".png") for name in
               ["desktop-top", "desktop-answer", "mobile-top", "mobile-table", "mobile-formula"]]
report = {
    "date": "2026-10-06", "status": "bounded_chapter_browser_passed", "reviewer": "root",
    "scope": "Live local production 1507, direct 1506/footer/sidebar/home navigation and full-title search; no all-site/device/model claim.",
    "formal": formal, "catalog": record("docs/.vitepress/theme/data/catalog.json"),
    "build": record("research/application-dense-build.json"), "session": "dense1507",
    "bootstrap": record("research/application-dense-browser-start.json"), "driver_calls": len(calls),
    "calls": record("research/application-dense-browser-calls.jsonl"), "viewports": viewports,
    "copied_chars": len(pasted), "copy_dom_source_saved_object_equal": True,
    "favorite_after_reload_then_removed": True, "reading_position_restored": [1300, 1300],
    "title_search_clicked": True, "previous_related_footer_roundtrip": True, "home_back_roundtrip": True,
    "final_console_and_page_errors_empty": True, "session_closed": True,
    "session_list_empty_confirmation": "e5f44a; immediate a591f1 list still showed shutdown session, no restart or second close.",
    "screenshots": screenshots,
    "visual_review": "All five PNGs personally viewed with view_image; desktop text/disclosure and mobile opening/table/matrices readable; wide content scrolls within its own container.",
    "retained_process_observations": [
        "c7c47c reader-story Python assertion ran before async search results arrived; all CLI calls exited 0. Same session b0799c observed results; 7c1595 fresh snapshot and actual result click completed navigation without redoing copy/persistence.",
        "Initial broadly scoped related_link actually selected sidebar. cf06ad separately observed and keyboard-followed the footer related link; both true paths retained.",
        "Some terminal summaries of old/new link inventories were truncated; full raw JSONL retained and accepted by explicit field checks, not claimed as manually full-read."
    ],
    "no_site_patch_required": True, "independent_review": "not_performed", "public_release": False,
}
save("research/application-dense-browser.json", report)
integration.update(status="author_review_static_build_and_bounded_browser_passed",
                   formal_static=record("research/application-dense-static-formal.json"),
                   build=record("research/application-dense-build.json"),
                   browser=record("research/application-dense-browser.json"), screenshots=screenshots,
                   remaining=["independent/final review", "remaining full book/reading/labs", "complete-edition public repository/Pages and online acceptance"])
save("research/application-dense-integration.json", integration, new=False)
acceptance = read("research/application-dense-source-acceptance.json")
acceptance.update(status="formal_chapter_author_review_static_build_and_bounded_browser_passed",
                  formal=formal, formal_integration=True, build=True, browser=True,
                  formal_static=record("research/application-dense-static-formal.json"),
                  integration=record("research/application-dense-integration.json"), remaining=integration["remaining"])
save("research/application-dense-source-acceptance.json", acceptance, new=False)
print(json.dumps({"status": report["status"], "calls": len(calls), "wide_containers": [2, 23],
                  "copy_chars": len(pasted), "screenshots_viewed": len(screenshots)}, ensure_ascii=False))
