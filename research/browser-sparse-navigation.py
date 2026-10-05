"""Follow live observed search, pager, related and home controls using native clicks/Enter."""
import argparse
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-sparse-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser = argparse.ArgumentParser()
parser.add_argument("--exe", required=True)
parser.add_argument("--result-ref", required=True)
args = parser.parse_args()
TITLE = "先做一个不用神经网络的检索器"
TARGET = "/15-applications/lexical-retrieval"


def run(label, command, script=None):
    record, value = driver.call(args.exe, label, command, script, emit=False)
    if record["exit_code"]:
        raise RuntimeError(record)
    return value


def links(label):
    return run(label, ["eval", "--stdin"], """
(() => ({
 url:location.href,
 footer:[...document.querySelectorAll('.VPDocFooter a')].map(a=>({text:a.textContent.trim(),href:a.href})),
 home:[...document.querySelectorAll('a')].filter(a=>a.textContent.trim()==='零基础入门大模型'
       && a.getBoundingClientRect().width>0).map(a=>({text:a.textContent.trim(),href:a.href}))
}))()
""")


def focus(label, selected, footer=True):
    selector = ".VPDocFooter a" if footer else "a"
    script = """
(() => {
 const selected = SELECTED;
 const anchor = [...document.querySelectorAll(SELECTOR)].find(a=>
   a.href===selected.href && a.textContent.trim()===selected.text && a.getBoundingClientRect().width>0);
 if (!anchor) throw Error('Observed navigation link disappeared');
 anchor.scrollIntoView({block:'center',behavior:'instant'});
 anchor.focus();
 return {text:anchor.textContent.trim(),href:anchor.href,focused:document.activeElement===anchor};
})()
""".replace("SELECTED", json.dumps(selected, ensure_ascii=False)).replace("SELECTOR", json.dumps(selector))
    assert run(label, ["eval", "--stdin"], script)["focused"]


# Caller provides the exact title option ref from the immediately preceding live search snapshot.
run("search_result_click", ["click", args.result_ref])
url = run("search_result_url", ["get", "url"]).strip()
assert url.split("#")[0].endswith(TARGET)
observed = links("chapter_links_observed")
previous = next(row for row in observed["footer"] if "上一节" in row["text"] and row["href"].endswith("/traceable-index"))
focus("previous_link_focus", previous)
run("previous_link_enter", ["press", "Enter"])
assert run("previous_chapter_url", ["get", "url"]).strip().endswith("/15-applications/traceable-index")
observed = links("previous_page_links_observed")
related = next(row for row in observed["footer"] if row["text"] == TITLE and row["href"].endswith(TARGET))
focus("related_link_focus", related)
run("related_link_enter", ["press", "Enter"])
assert run("returned_chapter_url", ["get", "url"]).strip().endswith(TARGET)
observed = links("home_link_observed")
home = next(row for row in observed["home"] if row["href"].endswith("/llm-from-zero/"))
focus("home_link_focus", home, footer=False)
run("home_link_enter", ["press", "Enter"])
assert run("home_url", ["get", "url"]).strip().endswith("/llm-from-zero/")
assert "从第一行代码" in run("home_heading", ["get", "text", "h1"])
run("home_back", ["back"])
assert run("home_return_url", ["get", "url"]).strip().endswith(TARGET)
print(json.dumps({"title_search_result_clicked": True, "previous_and_related_roundtrip": True,
                  "home_and_back": True}, ensure_ascii=False))
