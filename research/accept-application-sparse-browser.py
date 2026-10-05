"""Accept only recorded live actions, current source identities and personally viewed screenshots."""
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
TARGET="/15-applications/lexical-retrieval"
TITLE="先做一个不用神经网络的检索器"


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))


def record(name):
    raw=(ROOT/name).read_bytes()
    return {"path":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}


def save_new(name,value):
    with (ROOT/name).open("xb") as stream:
        stream.write((json.dumps(value,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))


calls=[json.loads(line) for line in (ROOT/"research/application-sparse-browser-calls.jsonl").read_text(encoding="utf-8").splitlines()]
occurrences={}
for row in calls:
    occurrences.setdefault(row["label"],[]).append(row)
duplicate_labels={label:len(rows) for label,rows in occurrences.items() if len(rows)>1}
assert duplicate_labels=={"desktop_closed_inventory":2}
# The two initial closed-state observations remain in the raw log. All adopted
# interaction labels below must be unique; do not silently choose a duplicate.
by_label={label:rows[0] for label,rows in occurrences.items() if len(rows)==1}


def value(label):
    row=by_label[label]
    assert row["exit_code"]==0,label
    decoded=row["stdout"]
    for _ in range(2):
        if not isinstance(decoded,str):
            break
        try:
            decoded=json.loads(decoded)
        except ValueError:
            break
    return decoded


failed=[row for row in calls if row["exit_code"]!=0]
assert len(failed)==1 and failed[0]["label"]=="search_title_fill"
assert failed[0]["command"]==["fill",TITLE]
assert by_label["search_title_fill_quoted_ref"]["command"]==["fill","@e4",TITLE]
assert 'searchbox "搜索" [ref=e4]' in value("search_dialog_refreshed_snapshot")
search_snapshot=value("search_results_snapshot")
assert f'option "{TITLE}" [selected, ref=e5]' in search_snapshot
assert by_label["search_result_click"]["command"]==["click","@e5"]
bootstrap=read("research/application-sparse-browser-start.json")
assert bootstrap["status"]=="cli_completed" and bootstrap["exit_code"]==0 and not bootstrap["stderr"]
assert TARGET in bootstrap["stdout"]
static=read("research/application-sparse-formal-static-v1.json")
formal=record(static["file"])
assert static["allPassed"] and formal["sha256"]==static["sha256"] and formal["bytes"]==static["bytes"]
build=read("research/application-sparse-build.json")
assert build["exit_code"]==0 and build["log"]==record(build["log"]["path"])
log=(ROOT/build["log"]["path"]).read_text(encoding="utf-8")
assert "Catalog: 217 articles, 7 navigation pages; ids, related pages and prerequisite graph checked." in log
assert "build complete in 131.58s." in log
catalog=read("docs/.vitepress/theme/data/catalog.json")
assert len(catalog)==224
assert sum(row["id"]=="course-lexical-retrieval" for row in catalog)==1
assert read("research/application-sparse-preview-gutcheck.json")["passed"]

viewports=[]
for phase,dimensions,wide_count in [("desktop",[1440,1000],5),("mobile",[390,844],31)]:
    inventory=value(phase+"_inventory")
    assert inventory["viewport"]==dimensions and inventory["url"].split("#")[0].endswith(TARGET)
    assert inventory["mathCount"]==inventory["displayMath"]==26
    assert not inventory["badMath"] and not inventory["mathErrors"] and not inventory["overlays"]
    assert inventory["rootWidth"]==inventory["rootScrollWidth"]
    assert len(inventory["answers"])==6 and all(row["open"] for row in inventory["answers"])
    for index in range(6):
        assert value(f"{phase}_answer_{index}_focus")["focused"]
        assert by_label[f"{phase}_answer_{index}_open"]["command"]==["press","Space"]
    scroll=read(f"research/application-sparse-scroll-{phase}.json")
    assert scroll["viewport"]==dimensions and scroll["all_moved"] and not scroll["root_overflow"]
    assert len(scroll["containers"])==wide_count==len(inventory["wide"])
    assert {row["index"] for row in scroll["containers"]}=={row["index"] for row in inventory["wide"]}
    for row in scroll["containers"]:
        prefix=f'{phase}_wide_{row["index"]}'
        assert by_label[prefix+"_arrow"]["command"]==["press","ArrowRight"]
        before,after=value(prefix+"_focus"),value(prefix+"_measure")
        assert row["before"]==before and row["after"]==after
        assert before["focused"] and after["focused"] and after["left"]>before["left"]
        assert row["moved"] is True
    viewports.append({"viewport":dimensions,"root_overflow":False,"math":26,"display_math":26,
                      "six_answers_opened_by_keyboard":True,"wide_containers_moved":wide_count,
                      "scroll_evidence":record(f"research/application-sparse-scroll-{phase}.json")})

focused=value("record_button_focus")
assert focused["focused"] and by_label["record_copy_keyboard"]["command"]==["press","Enter"]
assert by_label["native_paste"]["command"]==["press","Control+V"]
assert value("paste_probe")["focused"]
pasted=by_label["pasted_value"]["stdout"].rstrip("\r\n")
source=(ROOT/formal["path"]).read_text(encoding="utf-8")
expected=re.search(r"<!-- actual-evidence:main-d1-complete -->\s+```json\n([\s\S]*?)\n```",source).group(1)
assert pasted==expected==focused["text"] and len(pasted)==756
assert json.loads(pasted)==read("labs/88-lexical-retrieval/results/reference-v1/toy/main/response.json")["ranked"][0]
assert value("after_copy_url").strip().endswith(TARGET)
favorite=value("favorite_after_reload")
assert favorite["favorites"]==["course-lexical-retrieval"] and "已收藏" in favorite["favoriteButtons"]
before,after=value("bookmark_before_reload"),value("bookmark_after_reload")
assert before["scrollY"]==after["scrollY"]==before["bookmark"]["scrollY"]==after["bookmark"]["scrollY"]==1300
assert not after["favorites"] and not before["hash"] and not after["hash"]
assert by_label["bookmark_reload"]["command"]==["reload"]
assert value("search_result_url").strip().split("#")[0].endswith(TARGET)
assert value("previous_chapter_url").strip().endswith("/15-applications/traceable-index")
assert value("returned_chapter_url").strip().endswith(TARGET)
assert value("home_url").strip().endswith("/llm-from-zero/")
assert "从第一行代码" in value("home_heading")
assert value("home_return_url").strip().endswith(TARGET)
for label in ["previous_link_focus","related_link_focus","home_link_focus"]:
    assert value(label)["focused"]
for label in ["previous_link_enter","related_link_enter","home_link_enter"]:
    assert by_label[label]["command"]==["press","Enter"]
assert by_label["home_back"]["command"]==["back"]
for label in ["initial_errors","initial_console","final_errors","final_console"]:
    assert not value(label),label
final=value("final_page_state")
assert final["url"].endswith(TARGET) and final["rootWidth"]==final["rootScrollWidth"]
assert not final["badMath"] and not final["mathErrors"] and not final["overlays"]
assert all(row["open"] for row in final["answers"]) and final["mathCount"]==26
assert by_label["review_session_closed"]["command"]==["close"] and value("review_session_closed")

screenshots=[record("research/screenshots/application-sparse-"+name+".png") for name in
             ["desktop-top","desktop-answer","mobile-top","mobile-table","mobile-formula"]]
report={
    "date":"2026-10-05","status":"bounded_chapter_browser_passed","reviewer":"root",
    "scope":"Live local production 1506 only, including 1505/home navigation and current-title search; no all-site/device/model claim.",
    "formal":formal,"catalog":record("docs/.vitepress/theme/data/catalog.json"),
    "build":record("research/application-sparse-build.json"),
    "browser_cli_version":"0.27.0","session":"sparse1506",
    "bootstrap":record("research/application-sparse-browser-start.json"),
    "driver_calls":len(calls),"bootstrap_calls":1,"calls":record("research/application-sparse-browser-calls.jsonl"),
    "viewports":viewports,"copied_chars":len(pasted),"copy_dom_source_saved_object_equal":True,
    "favorite_after_reload_then_removed":True,"reading_position_restored":[1300,1300],
    "title_search_clicked":True,"previous_related_roundtrip":True,"home_back_roundtrip":True,
    "final_console_and_page_errors_empty":True,"session_closed":True,
    "session_list_empty_confirmation":"b7f92f","screenshots":screenshots,
    "visual_review":"All five PNGs personally viewed through view_image; readable desktop/mobile text and math, narrow wide content has visible horizontal scrollbar.",
    "retained_tooling_failure":{"label":failed[0]["label"],"command":failed[0]["command"],"stderr":failed[0]["stderr"],
                               "cause":"PowerShell treated unquoted @e4 as splatting; recorded command lacked the selector.",
                               "resolution":"Fresh snapshot confirmed @e4; quoted ref fill succeeded, then actual @e5 title click and URL checks passed."},
    "duplicate_observation_labels":duplicate_labels,
    "acceptance_script_correction":"Initial audit 21f104 assumed every label unique. Two actual closed inventories came from gut-check and disclosure setup; both are retained, and only unique adopted action labels are resolved.",
    "no_site_patch_required":True,"independent_review":"not_performed","public_release":False,
}
save_new("research/application-sparse-browser.json",report)
integration=read("research/application-sparse-integration.json")
integration.update(status="author_review_static_build_and_bounded_browser_passed",
                   formal_static=record("research/application-sparse-formal-static-v1.json"),
                   build=record("research/application-sparse-build.json"),
                   browser=record("research/application-sparse-browser.json"),
                   screenshots=screenshots,
                   remaining=["independent/final review","remaining full book/reading/labs","complete-edition public repository/Pages and online acceptance"])
(ROOT/"research/application-sparse-integration.json").write_bytes((json.dumps(integration,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
acceptance=read("research/application-sparse-source-acceptance.json")
acceptance.update(status="formal_chapter_author_review_static_build_and_bounded_browser_passed",
                  formal=formal,formal_integration=True,build=True,browser=True,
                  formal_static=record("research/application-sparse-formal-static-v1.json"),
                  integration=record("research/application-sparse-integration.json"),
                  remaining=integration["remaining"])
(ROOT/"research/application-sparse-source-acceptance.json").write_bytes((json.dumps(acceptance,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
preview=read("research/application-sparse-preview.json")
preview.update(browser_verification="passed",browser_evidence="research/application-sparse-browser.json",
               last_listener_observation="589045: 127.0.0.1:4295 PID43960 still listening, stderr empty")
(ROOT/"research/application-sparse-preview.json").write_bytes((json.dumps(preview,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({"status":report["status"],"calls":len(calls),"bootstrap_calls":1,"wide_containers":[5,31],
                  "copy_chars":len(pasted),"screenshots_reviewed":len(screenshots),"retained_failed_calls":len(failed)},ensure_ascii=False))
