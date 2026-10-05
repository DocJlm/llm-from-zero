"""Validate recorded 1511 reader interactions; no further browser/model work."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TARGET = "/15-applications/agent-control-loop"
TITLE = "多走几步以后，怎样让过程停得下来"


def read(name):
    return json.loads((ROOT / name).read_bytes())


def record(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def save(name, value, new=True):
    with (ROOT / name).open("xb" if new else "wb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


calls = [json.loads(line) for line in (ROOT / "research/application-agent-control-browser-calls.jsonl").read_text(encoding="utf-8").splitlines()]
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


static = read("research/application-agent-control-static-formal.json")
formal = record(static["file"])
assert static["allPassed"] and formal["sha256"] == static["sha256"] and formal["bytes"] == static["bytes"]
assert static["formulas"] == 58 and static["displayFormulas"] == 13 and static["solutions"] == 6
build = read("research/application-agent-control-build.json")
assert build["exit_code"] == 0 and build["log"] == record(build["log"]["path"])
log = (ROOT / build["log"]["path"]).read_text(encoding="utf-8")
assert "Catalog: 222 articles, 7 navigation pages; ids, related pages and prerequisite graph checked." in log
assert re.search(r"build complete in [0-9.]+s", log)
catalog = read("docs/.vitepress/theme/data/catalog.json")
assert len(catalog) == 229 and sum(p["kind"] == "navigation" for p in catalog) == 7
assert sum(p["id"] == "course-agent-control-loop" for p in catalog) == 1
integration = read("research/application-agent-control-integration.json")
for spec in integration["sources"]:
    assert spec == record(spec["path"])
previous = (ROOT / "docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md").read_bytes()
old, removed = re.subn(rb"  - course-agent-control-loop\r?\n", b"", previous, count=1)
assert removed == 1 and hashlib.sha256(old).hexdigest() == integration["previous_page_before"]["sha256"]
start = read("research/application-agent-control-browser-start.json")
assert start["status"] == "cli_completed" and start["exit_code"] == 0 and not start["stderr"]
viewports = []
for phase, dimensions in [("desktop", [1440, 1000]), ("mobile", [390, 844])]:
    inv = value(phase + "_inventory")
    assert inv["url"].split("#")[0].endswith(TARGET) and inv["viewport"] == dimensions
    assert inv["rootWidth"] == inv["rootScrollWidth"]
    assert inv["mathCount"] == 58 and inv["displayMath"] == 13 and inv["hiddenMathCount"] == 0
    assert not inv["badMath"] and not inv["mathErrors"] and not inv["overlays"]
    assert len(inv["answers"]) == 6 and all(a["open"] for a in inv["answers"])
    for i in range(6):
        assert value(f"{phase}_answer_{i}_focus")["focused"]
        command(f"{phase}_answer_{i}_open", ["press", "Space"])
    path = f"research/application-agent-control-scroll-{phase}.json"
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
    viewports.append({"viewport": dimensions, "root_overflow": False, "formulas": 58, "display_formulas": 13,
                      "six_solutions_opened_by_keyboard": True, "wide_containers_moved": count,
                      "scroll_evidence": record(path)})

focused = value("record_button_focus")
assert focused["focused"] and value("paste_probe")["focused"]
command("record_copy_keyboard", ["press", "Enter"])
command("native_paste", ["press", "Control+V"])
pasted = by_label["pasted_value"]["stdout"].rstrip("\r\n")
source = (ROOT / formal["path"]).read_text(encoding="utf-8")
python_blocks = re.findall(r"```python\n([\s\S]*?)\n```", source)
assert len(python_blocks) == 1
expected = python_blocks[0]
assert pasted == focused["text"] == expected
assert 'record["counters"]' in pasted and 'counts["decisions_started"]' in pasted
assert value("favorite_after_reload")["favorites"] == ["course-agent-control-loop"]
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
assert value("previous_chapter_url").strip().endswith("/15-applications/retrieval-answer-evaluation")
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
assert "No active sessions" in value("after_close_sessions")
screenshots = [record("research/application-agent-control-" + s + ".png") for s in (
    "desktop-intro", "desktop-response", "mobile-intro", "mobile-formula", "mobile-solution", "desktop-diagram", "mobile-diagram", "mobile-source", "desktop-diagram-right")]
report = {
    "date": datetime.now(timezone.utc).isoformat(), "status": "bounded_chapter_browser_passed", "reviewer": "root",
    "scope": "Local production 1511, 1510 footer roundtrip, home and exact title search; two viewports, not all-device/all-site acceptance.",
    "formal": formal, "build": record("research/application-agent-control-build.json"),
    "catalog": record("docs/.vitepress/theme/data/catalog.json"), "session": "agentcontrol1511",
    "bootstrap": record("research/application-agent-control-browser-start.json"), "driver_calls": len(calls),
    "repeated_observation_labels": len(calls) - len(by_label),
    "calls": record("research/application-agent-control-browser-calls.jsonl"), "viewports": viewports,
    "copied_chars": len(pasted), "copy_dom_python_source_equal": True,
    "favorite_after_reload_then_removed": True, "reading_position_restored": [1300, 1300],
    "reading_progress_restored": [before["bookmark"]["progress"], after["bookmark"]["progress"]], "title_search_clicked": True, "mermaid_svg_and_keyboard_source_passed": True,
    "previous_related_footer_roundtrip": True, "home_back_roundtrip": True,
    "console_and_page_errors_empty": True, "session_closed": True, "session_list_empty": True,
    "screenshots": screenshots,
    "visual_review": "All nine PNGs viewed. Heading/body, full Python result-reader code, mobile formulas and expanded answer readable. Desktop diagram left/right views cover all eight nodes; mobile diagram and source use bounded horizontal scrolling.",
    "retained_process_observations": [
        "Closed disclosures are distinguished from invalid visible math; after keyboard expansion all 58 math nodes have positive dimensions.",
        "Close returned success; immediate inventory briefly retained the closing session, then a single later inventory returned No active sessions. Both observations retained.",
        "ArrowRight moved every inventoried overflow container, including SVG and source. Supplemental End did not move the diagram horizontally; the right-side screenshot was positioned by scrollLeft, not counted as keyboard proof.",
        "Only existing build chunk-size advisory; no page/console errors or site patch required."
    ],
    "independent_review": "not_performed", "public_release": False,
}
save("research/application-agent-control-browser.json", report)
remaining = ["independent/final review", "remaining full book/reading/labs",
             "complete-edition public repository/Pages and online acceptance"]
integration.update(status="author_review_static_build_and_bounded_browser_passed",
    formal_static=record("research/application-agent-control-static-formal.json"),
    build=record("research/application-agent-control-build.json"), browser=record("research/application-agent-control-browser.json"),
    screenshots=screenshots, remaining=remaining)
save("research/application-agent-control-integration.json", integration, False)
acceptance = read("research/application-agent-control-source-acceptance.json")
acceptance.update(status="formal_chapter_author_review_static_build_and_bounded_browser_passed",
    formal=formal, formal_integration=True, build=True, browser=True,
    browser_status="bounded_desktop_mobile_svg_source_and_reader_story_passed",
    formal_static=record("research/application-agent-control-static-formal.json"),
    integration=record("research/application-agent-control-integration.json"), remaining=remaining)
save("research/application-agent-control-source-acceptance.json", acceptance, False)
print(json.dumps({"status": report["status"], "calls": len(calls), "wide_containers": [v["wide_containers_moved"] for v in viewports],
                  "copied_chars": len(pasted), "screenshots_viewed": len(screenshots)}, ensure_ascii=False))
