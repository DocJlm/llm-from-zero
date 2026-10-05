"""Drive copy, persistence and navigation using currently observed browser controls."""
import argparse
import importlib.util
import json
from pathlib import Path
import re

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-dense-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser = argparse.ArgumentParser()
parser.add_argument("--exe", required=True)
args = parser.parse_args()
TITLE = "怎样把问题和段落变成可比较的向量"
TARGET = "/15-applications/retrieval-vectors"
state = Path("research/browser-dense-state-probe.js").read_text(encoding="utf-8")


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


snap = snapshot("search_resume_snapshot")
match = re.search(r'option "' + re.escape(TITLE) + r'" \[.*?ref=(e\d+)\]', snap)
assert match, "Expected exact full-title result is absent; retain this snapshot."
run("search_result_click", ["click", "@" + match.group(1)])
snapshot("after_search_result_snapshot")
assert run("search_result_url", ["get", "url"]).strip().split("#")[0].endswith(TARGET)
links = evaluate("previous_links_observed", """[...document.querySelectorAll('.VPDocFooter a')].map(a=>({href:a.href,text:a.textContent.trim()}))""")
selected = next(a for a in links if a["text"].startswith("上一节") and a["href"].endswith("/15-applications/lexical-retrieval"))
focus_link("previous_link_focus", ".VPDocFooter a", selected)
run("previous_link_enter", ["press", "Enter"])
snapshot("previous_chapter_snapshot")
assert run("previous_chapter_url", ["get", "url"]).strip().endswith("/15-applications/lexical-retrieval")
links = evaluate("related_links_observed", """[...document.querySelectorAll('a')].filter(a=>a.getBoundingClientRect().width>0).map(a=>({href:a.href,text:a.textContent.trim()}))""")
selected = next(a for a in links if a["text"] == TITLE and a["href"].endswith(TARGET))
focus_link("related_link_focus", "a", selected)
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
print(json.dumps({"remaining_navigation_passed": True}, ensure_ascii=False))
