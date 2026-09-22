"""Accept only the recorded, actual 1504 browser outcomes and their exact scope."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def identity(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    calls = [json.loads(line) for line in (ROOT / "research/application-tools-browser-calls.jsonl").read_text(encoding="utf-8").splitlines()]
    records = {row["label"]: row for row in calls}
    assert len(records) == len(calls), "Labels must identify exact individual calls"

    def value(label):
        row = records[label]
        assert row["exit_code"] == 0, label
        current = row["stdout"].strip()
        for _ in range(3):
            if not isinstance(current, str):
                break
            try:
                current = json.loads(current)
            except ValueError:
                break
        return current

    target = "/15-applications/limited-tools"
    desktop, mobile = value("desktop_inventory"), value("mobile_inventory")
    for state in (desktop, mobile, value("final_page_state")):
        assert state["url"].split("#")[0].endswith(target)
        assert state["rootWidth"] == state["rootScrollWidth"]
        assert state["mathCount"] == 29 and state["displayMath"] == 7
        assert not state["badMath"] and not state["mathErrors"] and not state["overlays"]
        assert len(state["answers"]) == 6 and all(item["open"] and item["textLength"] > 100 for item in state["answers"])
    scrolls = {}
    for phase, count in (("desktop", 11), ("mobile", 25)):
        name = f"research/application-tools-scroll-{phase}.json"
        data = json.loads((ROOT / name).read_text(encoding="utf-8"))
        assert data["url"].split("#")[0].endswith(target)
        assert not data["root_overflow"] and data["all_moved"]
        assert len(data["containers"]) == count
        assert all(row["before"]["focused"] and row["after"]["left"] > row["before"]["left"] for row in data["containers"])
        scrolls[phase] = {"count": count, "evidence": identity(name)}
    pasted = records["pasted_value"]["stdout"].rstrip("\r\n")
    expected = (ROOT / "labs/86-limited-tools/parameters.json").read_text(encoding="utf-8").rstrip("\n")
    assert pasted == value("schema_button_focus")["text"] == expected
    assert value("schema_button_focus")["focused"]
    favorite = value("favorite_after_reload")
    assert favorite["favorites"] == ["course-limited-tools"] and "已收藏" in favorite["favoriteButtons"]
    before, after = value("bookmark_before_reload"), value("bookmark_after_reload")
    assert before["scrollY"] == after["scrollY"] == 1300
    assert before["bookmark"]["scrollY"] == after["bookmark"]["scrollY"] == 1300
    assert not before["hash"] and not after["hash"]
    assert not before["favorites"] and not after["favorites"]
    assert "收藏本篇" in after["favoriteButtons"]
    assert 'option "给助手一件工具，先写清怎样使用"' in value("search_results_snapshot")
    assert value("search_result_url").split("#")[0].endswith(target)
    assert value("prior_url_keyboard").endswith("/15-applications/structured-output")
    assert value("returned_chapter_url").endswith(target)
    assert value("related_link_focus")["focused"]
    assert value("home_url").endswith("/llm-from-zero/")
    assert "从第一行代码" in value("home_heading")
    assert value("home_return_url").endswith(target)
    assert not value("final_errors") and not value("final_console")
    assert "closed" in value("review_session_closed").lower()
    assert target in value("open_page")
    failures = [{"label": row["label"], "exit_code": row["exit_code"], "stderr": row["stderr"]}
                for row in calls if row["exit_code"]]
    assert {row["label"] for row in failures} == {"chapter_pager", "prior_chapter_click"}
    images = ["desktop-top", "desktop-answer", "mobile-top", "mobile-table", "mobile-formula"]
    report = {
        "status": "passed_bounded_two_viewports", "date": "2026-09-22",
        "scope": "Local production preview of 1504, real 1503 backlink/pager and home navigation; author UI review only, not whole-site, real-device or public-site acceptance.",
        "sources": [identity(name) for name in (
            "docs/zh-cn/course/15-applications/limited-tools.md",
            "docs/zh-cn/course/15-applications/structured-output.md")],
        "viewports": [desktop["viewport"], mobile["viewport"]],
        "math": {"count": 29, "display": 7, "positive_dimensions": True, "errors": 0},
        "six_solutions_keyboard_opened_at_both_widths": True, "scrolls": scrolls,
        "copy": {"characters": len(pasted), "exact_dom_source_match": True,
                 "method": "Focused actual copy button + Enter, separate blank tab textarea + native Ctrl+V; temporary tab closed."},
        "favorite_survives_reload_and_cleanup": True,
        "reading_scrollY_before_after_reload": [before["scrollY"], after["scrollY"]],
        "full_title_search_and_real_result_click": True,
        "previous_chapter_and_related_backlink": True, "home_roundtrip": True,
        "console_errors": [], "page_errors": [], "session_closed": True,
        "raw": identity("research/application-tools-browser-calls.jsonl"), "calls": len(calls),
        "screenshots": [{**identity(f"research/screenshots/application-tools-{name}.png"), "personally_viewed": True} for name in images],
        "retained_failed_actions": failures,
        "limits_and_diagnostics": [
            "The initial open collector did not return until browser close; a separate same-session get-url proved the page was already open. The CLI parent had exited while a daemon remained. Inherited output handles are a plausible explanation, not a traced OS-level proof. Its 775.669-second collector duration is not page-load time.",
            "No restart of browser or build was performed for this collector delay; original exec session 35128 completed with exit 0 after close (c97d91).",
            "A guessed aria-label selector failed; Pager's accessible name alone did not establish that DOM attribute.",
            "A semantic previous-link action failed and one offscreen ref click returned Done without navigation. Those URL snapshots stayed on 1504 and are excluded from successful navigation evidence. Explicit scroll/focus plus native Enter then reached 1503 and the observed related link returned to 1504.",
            "Broad interactive snapshots and final inventory were truncated in tool display; full CLI stdout remains in JSONL. Claims use targeted returns and checked fields.",
            "One Chromium session, two viewport sizes, no real mobile hardware, cross-browser or screen-reader audit.",
            "No style or reader-facing source changes were required during browser verification.",
        ],
    }
    with (ROOT / "research/application-tools-browser.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"status": report["status"], "calls": len(calls), "screenshots": len(images),
                      "desktop_scrolls": 11, "mobile_scrolls": 25, "copy_chars": len(pasted)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
