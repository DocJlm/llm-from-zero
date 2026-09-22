"""Assemble a bounded acceptance record from saved, actual browser returns."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]


def identity(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    calls_path = ROOT / "research/application-structured-browser-calls.jsonl"
    calls = [json.loads(line) for line in calls_path.read_text(encoding="utf-8").splitlines()]
    by_label = {r["label"]: r for r in calls}
    if len(calls) != len(by_label):
        raise ValueError("Duplicate labels need explicit review before acceptance")

    def value(label):
        row = by_label[label]
        assert row["exit_code"] == 0, label
        item = row["stdout"].strip()
        for _ in range(3):
            if not isinstance(item, str):
                break
            try:
                item = json.loads(item)
            except ValueError:
                break
        return item

    desktop = value("desktop_inventory")
    mobile = value("mobile_inventory")
    target = "/15-applications/structured-output"
    for row in (desktop, mobile, value("final_page_state")):
        assert row["url"].split("#")[0].endswith(target)
        assert row["rootWidth"] == row["rootScrollWidth"]
        assert row["mathCount"] == 24 and row["displayMath"] == 7
        assert not row["badMath"] and row["mathErrors"] == 0 and not row["overlays"]
    answers = value("six_answers_keyboard")["answers"]
    assert len(answers) == 6 and all(a["open"] and a["height"] > 100 for a in answers)
    expected = (ROOT / "labs/85-structured-output/schema.json").read_text(encoding="utf-8").rstrip("\n")
    pasted = by_label["pasted_value"]["stdout"].rstrip("\r\n")
    copied_dom = value("schema_button_focus_v2")["text"]
    assert pasted == copied_dom == expected
    assert "已收藏" in value("favorite_after_reload")
    assert "收藏本篇" in value("favorite_cleanup_snapshot")
    before, after = value("bookmark_before_reload"), value("bookmark_after_reload")
    assert before["scrollY"] == after["scrollY"] == 1300
    assert before["bookmark"]["scrollY"] == after["bookmark"]["scrollY"] == 1300
    assert not before["hash"] and not after["hash"]
    assert "让回答成为程序能检查的数据" in value("search_results_snapshot")
    assert value("search_result_url").split("#")[0].endswith(target)
    assert value("prior_chapter_url").endswith("/organizing-prompts")
    assert value("returned_chapter_url").endswith(target)
    assert "从第一行代码" in value("actual_home_heading")
    assert not value("final_errors") and not value("final_console")
    assert "closed" in value("review_session_closed").lower()

    scrolls = {}
    for phase, count in (("mobile", 18), ("desktop-corrected", 2)):
        path = ROOT / f"research/application-structured-scroll-{phase}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        live_inventory = value(phase + "_scroll_inventory")
        assert live_inventory["url"].split("#")[0].endswith(target)
        assert len(data["containers"]) == count and data["all_moved"]
        assert not data["root_overflow"]
        assert all(c["before"]["focused"] and c["after"]["left"] > c["before"]["left"]
                   for c in data["containers"])
        scrolls[phase] = identity(path.relative_to(ROOT).as_posix())

    wrong = ROOT / "research/application-structured-scroll-desktop.json"
    wrong_record = json.loads(wrong.read_text(encoding="utf-8"))
    wrong_record["accepted_for_1503"] = False
    wrong_record["actual_url"] = value("desktop_scroll_inventory")["url"]
    wrong_record["reason"] = "Earlier semantic home-link action failed; Back reached 1502. Retained as diagnostic evidence only."
    wrong.write_text(json.dumps(wrong_record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    images = [
        "desktop-top", "desktop-answer", "desktop-answer-v2",
        "mobile-top", "mobile-table", "mobile-formula",
    ]
    report = {
        "status": "passed_bounded_two_viewports", "date": "2026-09-22",
        "scope": "1503 production preview only, plus actual 1502 links and home navigation. Author review, not independent-agent review or whole-site/public acceptance.",
        "viewports": [desktop["viewport"], mobile["viewport"]],
        "sources": [identity(name) for name in [
            "docs/zh-cn/course/15-applications/structured-output.md",
            "docs/zh-cn/course/15-applications/organizing-prompts.md",
        ]],
        "call_count": len(calls), "raw": identity("research/application-structured-browser-calls.jsonl"),
        "math": {"count": 24, "display_count": 7, "positive_dimensions": True, "errors": 0},
        "six_solutions_keyboard_opened": True, "scroll_checks": scrolls,
        "copy": {"characters": len(pasted), "exact_dom_and_source_match": True,
                 "method": "Actual copy-button focus+Enter, separate blank-tab textarea, native Ctrl+V; blank tab closed."},
        "favorite_survived_reload_and_removed_after_test": True,
        "reading_position_before_after_reload": [before["scrollY"], after["scrollY"]],
        "full_title_search_and_real_navigation": True,
        "home_and_1502_roundtrip": True, "final_errors": [], "final_console": [],
        "session_closed": True,
        "screenshots": [{**identity(f"research/screenshots/application-structured-{name}.png"),
                         "viewed": True, "diagnostic_only": name == "desktop-answer"}
                        for name in images],
        "retained_limitations": [
            "Initial offscreen click batch returned success but answers remained closed; not accepted. Explicit scroll/focus/Space subsequently opened all six with measured heights.",
            "Clipboard read API denied permission; no permission grant requested. Verified real native paste into a temporary blank-page textarea instead.",
            "find nth focus was advertised in CLI help but returned unknown subaction; DOM focus plus actual Enter used on the observed copy button.",
            "Exact-name home locator failed. The subsequent Back led to 1502, so its six-container scroll report is excluded. Corrected 1503 report verifies two desktop containers.",
            "Some broad snapshots were truncated in tool display; complete CLI returns are retained in raw JSONL. Page interaction claims use targeted returns.",
            "One Chromium session and two widths; no real mobile hardware, cross-browser, screen-reader or whole-site audit claimed.",
            "No source/style fixes were needed during this bounded browser review.",
        ],
    }
    out = ROOT / "research/application-structured-browser.json"
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"status": report["status"], "calls": len(calls),
                      "copied_characters": len(pasted), "screenshots": len(images)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
