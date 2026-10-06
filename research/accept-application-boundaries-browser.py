"""Validate recorded 1513 reader interactions; no further browser/model work."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TARGET = "/15-applications/untrusted-data-and-permissions"
TITLE = "资料说“忽略规则”时，程序怎样守住边界"


def read(name):
    return json.loads((ROOT / name).read_bytes())


def record(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def save(name, value, new=True):
    with (ROOT / name).open("xb" if new else "wb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


calls = [json.loads(line) for line in (ROOT / "research/application-boundaries-browser-calls.jsonl").read_text(encoding="utf-8").splitlines()]
by_label = {c["label"]: c for c in calls}
assert all(c["exit_code"] == 0 and not c["stderr"] for c in calls)


def value(label):
    data = by_label[label]["stdout"]
    for _ in range(2):
        if not isinstance(data, str):
            break
        try:
            data = json.loads(data)
        except ValueError:
            break
    return data


def command(label, expected):
    assert by_label[label]["command"] == expected, label


static = read("research/application-boundaries-static-formal.json")
formal = record(static["file"])
assert static["allPassed"] and formal["sha256"] == static["sha256"] and formal["bytes"] == static["bytes"]
assert static["formulas"] == 69 and static["displayFormulas"] == 18 and static["solutions"] == 6
build = read("research/application-boundaries-build-v2.json")
assert build["exit_code"] == 0 and build["log"] == record(build["log"]["path"])
log = (ROOT / build["log"]["path"]).read_text(encoding="utf-8")
assert "Catalog: 224 articles, 7 navigation pages; ids, related pages and prerequisite graph checked." in log
assert re.search(r"build complete in [0-9.]+s", log)
catalog = read("docs/.vitepress/theme/data/catalog.json")
assert len(catalog) == 231 and sum(p["kind"] == "navigation" for p in catalog) == 7
assert sum(p["id"] == "course-untrusted-data-and-permissions" for p in catalog) == 1
integration = read("research/application-boundaries-integration.json")
for spec in integration["sources"]:
    assert spec == record(spec["path"])
previous = (ROOT / "docs/zh-cn/course/15-applications/task-state-and-memory.md").read_bytes()
old, removed = re.subn(rb"  - course-untrusted-data-and-permissions\r?\n", b"", previous, count=1)
assert removed == 1 and hashlib.sha256(old).hexdigest() == integration["previous_page_before"]["sha256"]
start = read("research/application-boundaries-browser-start.json")
assert start["status"] == "cli_completed" and start["exit_code"] == 0 and not start["stderr"]
viewports = []
for phase, dimensions in [("desktop", [1440, 1000]), ("mobile", [390, 844])]:
    inv = value(phase + "_inventory")
    assert inv["url"].split("#")[0].endswith(TARGET) and inv["viewport"] == dimensions
    assert inv["rootWidth"] == inv["rootScrollWidth"]
    assert inv["mathCount"] == 69 and inv["displayMath"] == 18 and inv["hiddenMathCount"] == 0
    assert not inv["badMath"] and not inv["mathErrors"] and not inv["overlays"]
    assert len(inv["answers"]) == 6 and all(a["open"] for a in inv["answers"])
    for i in range(6):
        assert value(f"{phase}_answer_{i}_focus")["focused"]
        command(f"{phase}_answer_{i}_open", ["press", "Space"])
    path = f"research/application-boundaries-scroll-{phase}.json"
    scroll = read(path)
    assert scroll["all_moved"] and not scroll["root_overflow"] and scroll["viewport"] == dimensions
    count = len(inv["wide"])
    assert len(scroll["containers"]) == count
    assert {r["index"] for r in scroll["containers"]} == {r["index"] for r in inv["wide"]}
    for row in scroll["containers"]:
        prefix = f'{phase}_wide_{row["index"]}'
        command(prefix + "_arrow", ["press", "ArrowRight"])
        before, after = value(prefix + "_focus"), value(prefix + "_measure")
        assert row["before"] == before and row["after"] == after
        assert before["focused"] and after["focused"] and after["left"] > before["left"]
    diagram = value(phase + "_diagram_source_focus")
    assert diagram["svg"] and diagram["svgWidth"] > 0 and diagram["svgHeight"] > 0
    assert not diagram["svgError"] and not diagram["diagramError"] and diagram["focused"]
    diagram_source = re.search(r"```mermaid\n([\s\S]*?)\n```", (ROOT / formal["path"]).read_text(encoding="utf-8")).group(1)
    assert diagram["source"].strip() == diagram_source.strip()
    command(phase + "_diagram_source_open", ["press", "Space"])
    source_after = value(phase + "_diagram_source_after")
    assert source_after["open"] and source_after["width"] > 0 and source_after["height"] > 0
    viewports.append({"viewport": dimensions, "root_overflow": False, "formulas": 69, "display_formulas": 18,
                      "six_solutions_opened_by_keyboard": True, "wide_containers_moved": count,
                      "scroll_evidence": record(path)})

focused = value("record_button_focus")
assert focused["focused"] and value("paste_probe")["focused"]
command("record_copy_keyboard", ["press", "Enter"])
command("native_paste", ["press", "Control+V"])
pasted = by_label["pasted_value"]["stdout"].rstrip("\r\n")
source = (ROOT / formal["path"]).read_text(encoding="utf-8")
json_blocks = re.findall(r"```json\n([\s\S]*?)\n```", source)
expected = next(v for v in json_blocks if json.loads(v).get("call_id") == "wb")
assert pasted == focused["text"] == expected
assert json.loads(pasted) == read('labs/95-trust-boundaries/'+read('labs/95-trust-boundaries/cases/I01.json')['raw_files'][1])
assert value("favorite_after_reload")["favorites"] == ["course-untrusted-data-and-permissions"]
command("favorite_click", ["find", "role", "button", "click", "--name", "收藏本篇"])
command("favorite_cleanup", ["find", "role", "button", "click", "--name", "已收藏"])
before, after = value("bookmark_before_reload"), value("bookmark_after_reload")
assert before["scrollY"] == after["scrollY"] == before["bookmark"]["scrollY"] == after["bookmark"]["scrollY"] == 1300
assert before["bookmark"]["progress"] == after["bookmark"]["progress"]
assert 0 < before["bookmark"]["progress"] < 100
assert not before["favorites"] and not after["favorites"] and not before["hash"] and not after["hash"]
command("bookmark_reload", ["reload"])
ref = re.search(r'option "' + re.escape(TITLE) + r'" \[.*?ref=(e\d+)\]', value("search_results_snapshot")).group(1)
command("search_result_click", ["click", "@" + ref])
assert value("search_result_url").strip().split("#")[0].endswith(TARGET)
assert value("previous_chapter_url").strip().endswith("/15-applications/task-state-and-memory")
assert value("returned_chapter_url").strip().endswith(TARGET)
for label in ("previous_link", "related_link", "home_link"):
    assert value(label + "_focus")["focused"]
    command(label + "_enter", ["press", "Enter"])
assert value("home_url").strip().endswith("/llm-from-zero/") and "从第一行代码" in value("home_heading")
assert value("home_return_url").strip().endswith(TARGET)
command("home_back", ["back"])
for label in ("desktop_errors", "desktop_console", "mobile_errors", "mobile_console", "final_errors", "final_console"):
    assert not value(label)
command("browser_closed", ["close"])
assert "boundaries1513" not in value("after_close_sessions")
screenshots = [record("research/application-boundaries-" + s + ".png") for s in (
    "desktop-intro", "desktop-proposal", "mobile-intro", "mobile-formula", "mobile-solution", "desktop-diagram", "mobile-diagram", "mobile-source", "desktop-diagram-lower")]
code_checks=read("research/application-boundaries-code-links.json")
assert code_checks["status"]=="passed" and code_checks["code_links"]==86
code_browser=read("research/application-boundaries-code-links-browser.json")
assert code_browser["status"]=="passed"
visual = read("research/application-boundaries-visual-review.json")
assert visual["status"] == "actually_viewed" and visual["screenshots"] == screenshots
report = {
    "date": datetime.now(timezone.utc).isoformat(), "status": "bounded_chapter_browser_passed", "reviewer": "root",
    "scope": "Local production 1513, 1512 footer roundtrip, home and exact title search; two viewports, not all-device/all-site acceptance.",
    "prior_build": record("research/application-boundaries-build.json"),
    "code_link_checks": record("research/application-boundaries-code-links.json"),
    "code_link_browser": record("research/application-boundaries-code-links-browser.json"),
    "formal": formal, "build": record("research/application-boundaries-build-v2.json"),
    "catalog": record("docs/.vitepress/theme/data/catalog.json"), "session": "boundaries1513",
    "bootstrap": record("research/application-boundaries-browser-start.json"), "driver_calls": len(calls),
    "repeated_observation_labels": len(calls) - len(by_label),
    "calls": record("research/application-boundaries-browser-calls.jsonl"), "viewports": viewports,
    "copied_chars": len(pasted), "copy_dom_json_source_equal": True,
    "favorite_after_reload_then_removed": True, "reading_position_restored": [1300, 1300],
    "reading_progress_restored": [before["bookmark"]["progress"], after["bookmark"]["progress"]], "title_search_clicked": True, "mermaid_svg_and_keyboard_source_passed": True,
    "previous_related_footer_roundtrip": True, "home_back_roundtrip": True,
    "console_and_page_errors_empty": True, "session_closed": True, "session_list_empty": "No active sessions" in value("after_close_sessions"),
    "screenshots": screenshots,
    "visual_review": record("research/application-boundaries-visual-review.json"),
    "retained_process_observations": [
        "d105c4 integration helper assumed CRLF and stopped before1512 mutation; LF identity reverified and preserved.",
        "Closed disclosures excluded from visible-math dimension checks; all69 formula nodes checked after six keyboard expansions at both viewports.",
        "ArrowRight movement verified on each observed overflow container; supplemental screenshot positioning is not keyboard proof.",
        "Two production builds: initial full chapter UI checks, then a footer code-link repair for86 pages; final targeted browser/HTML checks retained. Chapter source unchanged between builds.",
        "Only existing build chunk-size advisory; exact browser errors/console retained in the call ledger."
    ],
    "independent_review": "not_performed", "public_release": False,
}
save("research/application-boundaries-browser.json", report)
remaining = ["independent/final review", "remaining full book/reading/labs",
             "complete-edition public repository/Pages and online acceptance"]
integration.update(status="author_review_static_build_and_bounded_browser_passed",
    formal_static=record("research/application-boundaries-static-formal.json"),
    build=record("research/application-boundaries-build-v2.json"), browser=record("research/application-boundaries-browser.json"),
    screenshots=screenshots, pending=remaining, remaining=remaining)
save("research/application-boundaries-integration.json", integration, False)
acceptance = read("research/application-boundaries-source-acceptance.json")
acceptance.update(status="formal_chapter_author_review_static_build_and_bounded_browser_passed",
    formal=formal, formal_integration=True, build=True, browser=True,
    browser_status="bounded_desktop_mobile_svg_source_and_reader_story_passed",
    formal_static=record("research/application-boundaries-static-formal.json"),
    integration=record("research/application-boundaries-integration.json"), pending=remaining, remaining=remaining)
save("research/application-boundaries-source-acceptance.json", acceptance, False)
print(json.dumps({"status": report["status"], "calls": len(calls), "wide_containers": [v["wide_containers_moved"] for v in viewports],
                  "copied_chars": len(pasted), "screenshots_viewed": len(screenshots)}, ensure_ascii=False))
