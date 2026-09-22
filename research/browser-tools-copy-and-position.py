"""Verify the observed schema copy button by native paste in a temporary tab."""
import argparse
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-tools-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


def main():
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
 const item = document.querySelectorAll('.vp-doc details')[3];
 if (!item.open) throw Error('Observed solution is closed');
 item.scrollIntoView({block:'center',behavior:'instant'});
 return {open:item.open,height:item.getBoundingClientRect().height};
})()
""")
    run("desktop_answer_screenshot", ["screenshot", "research/screenshots/application-tools-desktop-answer.png"])
    _, focused = run("schema_button_focus", ["eval", "--stdin"], """
(() => {
 const block = document.querySelectorAll('.vp-doc div.language-json')[4];
 const text = block.querySelector('code').textContent;
 if (!text.includes('"$schema"') || !text.includes('"get_course_card"')) throw Error('Wrong schema block');
 const button = block.querySelector('button.copy');
 button.scrollIntoView({block:'center',behavior:'instant'});
 button.focus();
 return {focused:document.activeElement===button,text};
})()
""")
    assert focused["focused"]
    run("schema_copy_keyboard", ["press", "Enter"])
    run("paste_tab", ["tab", "new", "about:blank"])
    run("paste_probe", ["eval", "--stdin"], Path("research/browser-tools-paste-probe.js").read_text(encoding="utf-8"))
    run("native_paste", ["press", "Control+V"])
    raw, _ = run("pasted_value", ["get", "value", "#tools-paste-probe"])
    pasted = raw["stdout"].rstrip("\r\n")
    expected = Path("labs/86-limited-tools/parameters.json").read_text(encoding="utf-8").rstrip("\n")
    assert pasted == focused["text"] == expected
    run("close_paste_probe", ["tab", "close"])
    _, url = run("after_copy_url", ["get", "url"])
    assert url.strip().endswith("/15-applications/limited-tools")
    run("top_after_copy", ["eval", "--stdin"], "window.scrollTo({top:0,behavior:'instant'}); location.href")
    print(json.dumps({"copied_characters": len(pasted), "exact_dom_source_match": True}))


if __name__ == "__main__":
    main()
