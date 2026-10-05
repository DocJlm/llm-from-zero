"""Check recorded live 1508 browser actions against current built source identities."""
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
TARGET="/15-applications/fusion-and-reranking"
TITLE="找到候选以后，再检查谁真的相关"
def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))
def record(name):
    raw=(ROOT/name).read_bytes()
    return {"path":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def save(name,value,new=True):
    with (ROOT/name).open("xb" if new else "wb") as f:
        f.write((json.dumps(value,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))

calls=[json.loads(line) for line in (ROOT/"research/application-rerank-browser-calls.jsonl").read_text(encoding="utf-8").splitlines()]
# Initial viewport harness had a bad scrollbar assertion, then was corrected.
# Preserve all repeated observations; acceptance uses the final named observation.
by_label={row["label"]:row for row in calls}
assert all(r["exit_code"]==0 and not r["stderr"] for r in calls)
def value(label):
    data=by_label[label]["stdout"]
    for _ in range(2):
        if not isinstance(data,str): break
        try: data=json.loads(data)
        except ValueError: break
    return data
def command(label,expected):
    assert by_label[label]["command"]==expected,label

static=read("research/application-rerank-static-formal.json")
formal=record(static["file"])
assert static["allPassed"] and static["sha256"]==formal["sha256"] and static["bytes"]==formal["bytes"]
assert static["formulas"]==static["displayFormulas"]==28
build=read("research/application-rerank-build.json")
assert build["exit_code"]==0 and build["log"]==record(build["log"]["path"])
log=(ROOT/build["log"]["path"]).read_text(encoding="utf-8")
assert "Catalog: 219 articles, 7 navigation pages; ids, related pages and prerequisite graph checked." in log
assert "build complete in 143.04s." in log
catalog=read("docs/.vitepress/theme/data/catalog.json")
assert len(catalog)==226 and sum(p.get("kind")=="navigation" for p in catalog)==7
assert sum(p["id"]=="course-fusion-and-reranking" for p in catalog)==1
integration=read("research/application-rerank-integration.json")
for src in integration["sources"]: assert src==record(src["path"])
previous=(ROOT/"docs/zh-cn/course/15-applications/retrieval-vectors.md").read_bytes()
removed=previous.replace(b"  - course-fusion-and-reranking\r\n",b"",1)
if removed==previous: removed=previous.replace(b"  - course-fusion-and-reranking\n",b"",1)
assert hashlib.sha256(removed).hexdigest()==integration["previous_page_before"]["sha256"]
start=read("research/application-rerank-browser-start.json")
assert start["status"]=="cli_completed" and start["exit_code"]==0 and not start["stderr"]

viewports=[]
for phase,dimensions,count in [("desktop",[1440,1000],3),("mobile",[390,844],31)]:
    inv=value(phase+"_inventory")
    assert inv["viewport"]==dimensions and inv["url"].split("#")[0].endswith(TARGET)
    assert inv["rootWidth"]==inv["rootScrollWidth"]
    assert inv["mathCount"]==inv["displayMath"]==28
    assert not inv["badMath"] and not inv["mathErrors"] and not inv["overlays"]
    assert len(inv["answers"])==6 and all(r["open"] for r in inv["answers"])
    for i in range(6):
        assert value(f"{phase}_answer_{i}_focus")["focused"]
        command(f"{phase}_answer_{i}_open",["press","Space"])
    scroll_path=f"research/application-rerank-scroll-{phase}.json"
    scroll=read(scroll_path)
    assert scroll["viewport"]==dimensions and scroll["all_moved"] and not scroll["root_overflow"]
    assert len(scroll["containers"])==count==len(inv["wide"])
    assert {r["index"] for r in scroll["containers"]}=={r["index"] for r in inv["wide"]}
    for row in scroll["containers"]:
        prefix=f'{phase}_wide_{row["index"]}'
        command(prefix+"_arrow",["press","ArrowRight"])
        before,after=value(prefix+"_focus"),value(prefix+"_measure")
        assert row["before"]==before and row["after"]==after
        assert before["focused"] and after["focused"] and after["left"]>before["left"]
    viewports.append({"viewport":dimensions,"root_overflow":False,"formulas":28,
                      "six_solutions_opened_by_keyboard":True,"wide_containers_moved":count,
                      "scroll_evidence":record(scroll_path)})

focused=value("record_button_focus")
assert focused["focused"] and value("paste_probe")["focused"]
command("record_copy_keyboard",["press","Enter"])
command("native_paste",["press","Control+V"])
pasted=by_label["pasted_value"]["stdout"].rstrip("\r\n")
source=(ROOT/formal["path"]).read_text(encoding="utf-8")
json_blocks=re.findall(r"```json\n([\s\S]*?)\n```",source)
expected=next(text for text in json_blocks if isinstance(json.loads(text).get("final"),list))
assert pasted==focused["text"]==expected
assert json.loads(pasted)==read("research/reading/application-rerank-chapter-evidence.json")["main_projection"]
assert value("favorite_after_reload")["favorites"]==["course-fusion-and-reranking"]
command("favorite_click",["find","role","button","click","--name","收藏本篇"])
command("favorite_cleanup",["find","role","button","click","--name","已收藏"])
before,after=value("bookmark_before_reload"),value("bookmark_after_reload")
assert before["scrollY"]==after["scrollY"]==before["bookmark"]["scrollY"]==after["bookmark"]["scrollY"]==1300
assert not before["favorites"] and not after["favorites"] and not before["hash"] and not after["hash"]
command("bookmark_reload",["reload"])
search=value("search_results_snapshot")
ref=re.search(r'option "'+re.escape(TITLE)+r'" \[.*?ref=(e\d+)\]',search).group(1)
command("search_result_click",["click","@"+ref])
assert value("search_result_url").strip().split("#")[0].endswith(TARGET)
assert value("previous_chapter_url").strip().endswith("/15-applications/retrieval-vectors")
assert value("returned_chapter_url").strip().endswith(TARGET)
for label in ("previous_link","related_link"):
    assert value(label+"_focus")["focused"]
    assert "'.VPDocFooter a'" in by_label[label+"_focus"]["stdin_script"] or '".VPDocFooter a"' in by_label[label+"_focus"]["stdin_script"]
    command(label+"_enter",["press","Enter"])
assert value("home_url").strip().endswith("/llm-from-zero/")
assert "从第一行代码" in value("home_heading")
assert value("home_return_url").strip().endswith(TARGET)
command("home_back",["back"])
for label in ("desktop_errors","desktop_console","mobile_errors","mobile_console","final_errors","final_console"):
    assert not value(label)
final=value("final_page_state")
assert final["url"].endswith(TARGET) and final["rootWidth"]==final["rootScrollWidth"]
assert final["mathCount"]==28 and not final["badMath"] and all(r["open"] for r in final["answers"])
command("review_session_closed",["close"])
assert "No active sessions" in value("after_close_sessions")
screenshots=[record("research/application-rerank-"+s+".png") for s in
             ("desktop-intro","desktop-result","mobile-intro","mobile-formula","mobile-solution")]
report={"date":"2026-10-06","status":"bounded_chapter_browser_passed","reviewer":"root",
 "scope":"Local production 1508, 1507 footer roundtrip, home and title search; desktop/mobile viewport checks, not all-device or all-site acceptance.",
 "formal":formal,"build":record("research/application-rerank-build.json"),
 "catalog":record("docs/.vitepress/theme/data/catalog.json"),"session":"rerank1508",
 "bootstrap":record("research/application-rerank-browser-start.json"),
 "driver_calls":len(calls),"repeated_observation_labels":len(calls)-len(by_label),
 "calls":record("research/application-rerank-browser-calls.jsonl"),"viewports":viewports,
 "copied_chars":len(pasted),"copy_dom_source_saved_object_equal":True,
 "favorite_after_reload_then_removed":True,"reading_position_restored":[1300,1300],
 "title_search_clicked":True,"previous_related_footer_roundtrip":True,"home_back_roundtrip":True,
 "console_and_page_errors_empty":True,"session_closed":True,"session_list_empty":True,
 "screenshots":screenshots,
 "visual_review":"All five PNGs viewed; heading/body, real JSON, mobile formula and expanded answer readable. Wide content stays in keyboard-scrollable containers.",
 "retained_process_observations":["d3256b harness initially equated layout clientWidth with viewport; native 15px vertical scrollbar makes this false. DOM showed root 1425/1425, no overflow. Corrected to compare root widths plus separately verify viewport; 6e426d completed capture. No site patch or model run."],
 "independent_review":"not_performed","public_release":False}
save("research/application-rerank-browser.json",report)
remaining=["independent/final review","remaining full book/reading/labs","complete-edition public repository/Pages and online acceptance"]
integration.update(status="author_review_static_build_and_bounded_browser_passed",
                   formal_static=record("research/application-rerank-static-formal.json"),
                   build=record("research/application-rerank-build.json"),
                   browser=record("research/application-rerank-browser.json"),screenshots=screenshots,remaining=remaining)
save("research/application-rerank-integration.json",integration,False)
acceptance=read("research/application-rerank-source-acceptance.json")
acceptance.update(status="formal_chapter_author_review_static_build_and_bounded_browser_passed",
                  formal=formal,formal_integration=True,build=True,browser=True,
                  formal_static=record("research/application-rerank-static-formal.json"),
                  integration=record("research/application-rerank-integration.json"),remaining=remaining)
save("research/application-rerank-source-acceptance.json",acceptance,False)
print(json.dumps({"status":report["status"],"calls":len(calls),"wide_containers":[3,31],
                  "copied_chars":len(pasted),"screenshots_viewed":len(screenshots)},ensure_ascii=False))
