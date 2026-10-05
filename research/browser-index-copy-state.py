"""Use the observed copy/favorite controls; verify native paste and reload state."""
import argparse
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-index-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser = argparse.ArgumentParser()
parser.add_argument("--exe", required=True)
args = parser.parse_args()


def run(label, command, script=None):
    record, value = driver.call(args.exe, label, command, script, emit=False)
    if record["exit_code"]:
        raise RuntimeError(record)
    return record, value


run("desktop_answer_position", ["eval", "--stdin"], """
(() => {
 const detail = document.querySelectorAll('.vp-doc details')[3];
 if (!detail.open) throw Error('Observed answer not open');
 detail.scrollIntoView({block:'center',behavior:'instant'});
 return {open:detail.open,height:detail.getBoundingClientRect().height};
})()
""")
run("desktop_answer_screenshot", ["screenshot", "research/screenshots/application-index-desktop-answer.png"])
_, focused = run("schema_button_focus", ["eval", "--stdin"], """
(() => {
 const block = document.querySelectorAll('.vp-doc div.language-json')[4];
 const text = block.querySelector('code').textContent;
 if (!text.includes('"$schema"') || !text.includes('source-span-v1')) throw Error('Observed schema changed');
 const button = block.querySelector('button.copy');
 button.scrollIntoView({block:'center',behavior:'instant'});
 button.focus();
 return {focused:document.activeElement===button,text};
})()
""")
assert focused["focused"]
run("schema_copy_keyboard", ["press", "Enter"])
run("paste_tab", ["tab", "new", "about:blank"])
run("paste_probe", ["eval", "--stdin"], Path("research/browser-index-paste-probe.js").read_text(encoding="utf-8"))
run("native_paste", ["press", "Control+V"])
record, _ = run("pasted_value", ["get", "value", "#tools-paste-probe"])
pasted = record["stdout"].rstrip("\r\n")
expected = Path("labs/87-traceable-index/location.schema.json").read_text(encoding="utf-8").rstrip("\n")
assert pasted == focused["text"] == expected
run("close_paste_probe", ["tab", "close"])
_, url = run("after_copy_url", ["get", "url"])
assert url.strip().endswith("/15-applications/traceable-index")
top = Path("research/browser-tools-top.js").read_text(encoding="utf-8")
state = Path("research/browser-tools-reading-state.js").read_text(encoding="utf-8")
run("top_after_copy", ["eval", "--stdin"], top)
run("favorite_click", ["find", "role", "button", "click", "--name", "收藏本篇"])
run("favorite_reload", ["reload"])
_, favorite = run("favorite_after_reload", ["eval", "--stdin"], state)
assert favorite["favorites"] == ["course-traceable-index"] and "已收藏" in favorite["favoriteButtons"]
run("favorite_cleanup", ["find", "role", "button", "click", "--name", "已收藏"])
run("bookmark_top", ["eval", "--stdin"], top)
run("bookmark_scroll", ["scroll", "down", "1300"])
run("bookmark_settle", ["wait", "500"])
_, before = run("bookmark_before_reload", ["eval", "--stdin"], state)
run("bookmark_reload", ["reload"])
_, after = run("bookmark_after_reload", ["eval", "--stdin"], state)
assert before["scrollY"] == after["scrollY"] == 1300
assert before["bookmark"]["scrollY"] == after["bookmark"]["scrollY"] == 1300
assert not before["hash"] and not after["hash"] and not after["favorites"]
run("desktop_top_after_state", ["eval", "--stdin"], top)
print(json.dumps({"copy_chars": len(pasted), "exact_paste": True, "favorite_persisted_then_removed": True,
                  "bookmark_scroll_before_after": [before["scrollY"], after["scrollY"]]}, ensure_ascii=False))
