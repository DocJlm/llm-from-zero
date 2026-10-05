"""Verify actual D1 copy/paste and current chapter favorite/reading state."""
import argparse
import importlib.util
import json
from pathlib import Path
import re

spec=importlib.util.spec_from_file_location("driver",Path(__file__).with_name("browser-sparse-driver.py"))
driver=importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser=argparse.ArgumentParser()
parser.add_argument("--exe",required=True)
args=parser.parse_args()


def run(label, command, script=None):
    record,value=driver.call(args.exe,label,command,script,emit=False)
    if record["exit_code"]:
        raise RuntimeError(record)
    return record,value


run("desktop_answer_position",["eval","--stdin"],"""
(() => {
 const detail=document.querySelectorAll('.vp-doc details')[3];
 if (!detail.open) throw Error('Observed answer not open');
 detail.scrollIntoView({block:'center',behavior:'instant'});
 return {open:detail.open,height:detail.getBoundingClientRect().height};
})()
""")
run("desktop_answer_screenshot",["screenshot","research/screenshots/application-sparse-desktop-answer.png"])
_,focused=run("record_button_focus",["eval","--stdin"],"""
(() => {
 const block=document.querySelectorAll('.vp-doc div.language-json')[5];
 const text=block.querySelector('code').textContent;
 const value=JSON.parse(text);
 if (value.doc_id!=='D1' || value.contributions.length!==2) throw Error('Observed complete D1 record changed');
 const button=block.querySelector('button.copy');
 button.scrollIntoView({block:'center',behavior:'instant'});
 button.focus();
 return {focused:document.activeElement===button,text};
})()
""")
assert focused["focused"]
run("record_copy_keyboard",["press","Enter"])
run("paste_tab",["tab","new","about:blank"])
run("paste_probe",["eval","--stdin"],Path("research/browser-sparse-paste-probe.js").read_text(encoding="utf-8"))
run("native_paste",["press","Control+V"])
record,_=run("pasted_value",["get","value","#tools-paste-probe"])
pasted=record["stdout"].rstrip("\r\n")
source=Path("docs/zh-cn/course/15-applications/lexical-retrieval.md").read_text(encoding="utf-8")
expected=re.search(r"<!-- actual-evidence:main-d1-complete -->\s+```json\n([\s\S]*?)\n```",source).group(1)
assert pasted == focused["text"] == expected
actual=json.loads(Path("labs/88-lexical-retrieval/results/reference-v1/toy/main/response.json").read_text(encoding="utf-8"))
assert json.loads(pasted)==actual["ranked"][0]
run("close_paste_probe",["tab","close"])
_,url=run("after_copy_url",["get","url"])
assert url.strip().endswith("/15-applications/lexical-retrieval")
top=Path("research/browser-tools-top.js").read_text(encoding="utf-8")
state=Path("research/browser-tools-reading-state.js").read_text(encoding="utf-8")
run("top_after_copy",["eval","--stdin"],top)
run("favorite_click",["find","role","button","click","--name","收藏本篇"])
run("favorite_reload",["reload"])
_,favorite=run("favorite_after_reload",["eval","--stdin"],state)
assert favorite["favorites"]==["course-lexical-retrieval"] and "已收藏" in favorite["favoriteButtons"]
run("favorite_cleanup",["find","role","button","click","--name","已收藏"])
run("bookmark_top",["eval","--stdin"],top)
run("bookmark_scroll",["scroll","down","1300"])
run("bookmark_settle",["wait","500"])
_,before=run("bookmark_before_reload",["eval","--stdin"],state)
run("bookmark_reload",["reload"])
_,after=run("bookmark_after_reload",["eval","--stdin"],state)
assert before["scrollY"]==after["scrollY"]==1300
assert before["bookmark"]["scrollY"]==after["bookmark"]["scrollY"]==1300
assert not before["hash"] and not after["hash"] and not after["favorites"]
run("desktop_top_after_state",["eval","--stdin"],top)
result={"copy_chars":len(pasted),"exact_dom_source_saved_object":True,
        "favorite_persisted_then_removed":True,"bookmark_scroll_before_after":[before["scrollY"],after["scrollY"]]}
with Path("research/application-sparse-copy-state.json").open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(result,stream,ensure_ascii=False,indent=2)
    stream.write("\n")
print(json.dumps(result,ensure_ascii=False))
