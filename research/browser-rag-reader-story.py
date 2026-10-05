"""Drive copy, persistence and navigation using currently observed browser controls."""
import argparse
import importlib.util
import json
from pathlib import Path
import re

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-rag-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser = argparse.ArgumentParser()
parser.add_argument("--exe", required=True)
args = parser.parse_args()
TITLE = "把检索和有依据的回答接起来"
TARGET = "/15-applications/retrieval-grounded-answers"
state = Path("research/browser-rag-state-probe.js").read_text(encoding="utf-8")


def run(label, command, script=None):
    rec, value = driver.call(args.exe, label, command, script)
    assert rec["exit_code"] == 0, rec
    return value


def evaluate(label, script):
    return run(label, ["eval", "--stdin"], script)


def snapshot(label):
    return run(label, ["snapshot", "-i"])


def focus_link(label, selector, selected):
    value = evaluate(label, """
(() => {
 const selected = %s;
 const anchor = [...document.querySelectorAll(%s)].find(a =>
   a.href===selected.href && a.textContent.trim()===selected.text && a.getBoundingClientRect().width>0);
 if (!anchor) throw Error('Observed link disappeared');
 anchor.scrollIntoView({block:'center',behavior:'instant'});
 anchor.focus();
 return {text:anchor.textContent.trim(),href:anchor.href,focused:document.activeElement===anchor};
})()
""" % (json.dumps(selected, ensure_ascii=False), json.dumps(selector)))
    assert value["focused"]


copy = evaluate("record_button_focus", """
(() => {
 const blocks=[...document.querySelectorAll('.vp-doc div.language-json')];
 const block=blocks.find(el => {
   const v=JSON.parse(el.querySelector('code').textContent);
   return v.status==='answered' && v.claims?.[0]?.text==='甲组共调整8次。';
 });
 if (!block) throw Error('Expected complete F01 authored response is absent');
 const text=block.querySelector('code').textContent;
 const button=block.querySelector('button.copy');
 button.scrollIntoView({block:'center',behavior:'instant'}); button.focus();
 return {focused:document.activeElement===button,text};
})()
""")
assert copy["focused"]
run("record_copy_keyboard", ["press", "Enter"])
run("paste_tab", ["tab", "new", "about:blank"])
assert evaluate("paste_probe", Path("research/browser-rag-paste-probe.js").read_text(encoding="utf-8"))["focused"]
run("native_paste", ["press", "Control+V"])
rec, parsed = driver.call(args.exe, "pasted_value", ["get", "value", "#tools-paste-probe"])
assert rec["exit_code"] == 0
pasted = rec["stdout"].rstrip("\r\n")
assert pasted == copy["text"]
fixtures = [json.loads(line) for line in Path("labs/91-grounded-answers/responses.jsonl").read_text(encoding="utf-8").splitlines()]
expected = json.loads(next(f for f in fixtures if f["fixture_id"] == "F01")["raw_response"])
assert json.loads(pasted) == expected
run("close_paste_probe", ["tab", "close"])
assert run("after_copy_url", ["get", "url"]).strip().endswith(TARGET)
evaluate("top_after_copy", "window.scrollTo({top:0,behavior:'instant'}); location.href")
snap = snapshot("before_favorite_snapshot")
assert 'button "收藏本篇"' in snap
run("favorite_click", ["find", "role", "button", "click", "--name", "收藏本篇"])
run("favorite_reload", ["reload"])
snap = snapshot("after_favorite_reload_snapshot")
assert 'button "已收藏"' in snap
favorite = evaluate("favorite_after_reload", state)
assert favorite["favorites"] == ["course-retrieval-grounded-answers"]
run("favorite_cleanup", ["find", "role", "button", "click", "--name", "已收藏"])
evaluate("bookmark_top", "window.scrollTo({top:0,behavior:'instant'}); location.href")
run("bookmark_scroll", ["scroll", "down", "1300"])
run("bookmark_settle", ["wait", "500"])
before = evaluate("bookmark_before_reload", state)
run("bookmark_reload", ["reload"])
snapshot("after_bookmark_reload_snapshot")
after = evaluate("bookmark_after_reload", state)
assert before["scrollY"] == after["scrollY"] == before["bookmark"]["scrollY"] == after["bookmark"]["scrollY"] == 1300
assert not after["favorites"] and not before["hash"] and not after["hash"]
evaluate("top_before_search", "window.scrollTo({top:0,behavior:'instant'}); location.href")
snap = snapshot("before_search_snapshot")
assert 'button "搜索教程"' in snap
run("search_open", ["find", "role", "button", "click", "--name", "搜索教程"])
snap = snapshot("search_dialog_snapshot")
ref = re.search(r'searchbox "搜索" \[.*?ref=(e\d+)\]', snap).group(1)
run("search_title_fill", ["fill", "@" + ref, TITLE])
run("search_results_ready", ["wait", "[role=option]"])
snap = snapshot("search_results_snapshot")
match = re.search(r'option "' + re.escape(TITLE) + r'" \[.*?ref=(e\d+)\]', snap)
assert match, "Expected exact full-title result is absent; retain this snapshot."
run("search_result_click", ["click", "@" + match.group(1)])
snapshot("after_search_result_snapshot")
assert run("search_result_url", ["get", "url"]).strip().split("#")[0].endswith(TARGET)
links = evaluate("previous_links_observed", """[...document.querySelectorAll('.VPDocFooter a')].map(a=>({href:a.href,text:a.textContent.trim()}))""")
selected = next(a for a in links if a["text"].startswith("上一节") and a["href"].endswith("/15-applications/fusion-and-reranking"))
focus_link("previous_link_focus", ".VPDocFooter a", selected)
run("previous_link_enter", ["press", "Enter"])
snapshot("previous_chapter_snapshot")
assert run("previous_chapter_url", ["get", "url"]).strip().endswith("/15-applications/fusion-and-reranking")
links = evaluate("related_links_observed", """[...document.querySelectorAll('.VPDocFooter a')].filter(a=>a.getBoundingClientRect().width>0).map(a=>({href:a.href,text:a.textContent.trim()}))""")
selected = next(a for a in links if a["text"] == TITLE and a["href"].endswith(TARGET))
focus_link("related_link_focus", ".VPDocFooter a", selected)
run("related_link_enter", ["press", "Enter"])
snapshot("returned_chapter_snapshot")
assert run("returned_chapter_url", ["get", "url"]).strip().endswith(TARGET)
links = evaluate("home_links_observed", """[...document.querySelectorAll('a')].filter(a=>a.textContent.trim()==='零基础入门大模型').map(a=>({href:a.href,text:a.textContent.trim()}))""")
selected = next(a for a in links if a["href"].endswith("/llm-from-zero/"))
focus_link("home_link_focus", "a", selected)
run("home_link_enter", ["press", "Enter"])
snapshot("home_snapshot")
assert run("home_url", ["get", "url"]).strip().endswith("/llm-from-zero/")
assert "从第一行代码" in evaluate("home_heading", "document.querySelector('h1')?.textContent")
run("home_back", ["back"])
snapshot("home_return_snapshot")
assert run("home_return_url", ["get", "url"]).strip().endswith(TARGET)
print(json.dumps({"reader_story_passed": True, "copied_chars": len(pasted)}, ensure_ascii=False))
