"""Capture targets from the live 1505 mobile inventory, then record errors and close."""
import argparse
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-index-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser = argparse.ArgumentParser()
parser.add_argument("--exe", required=True)
args = parser.parse_args()
for name, index, tag in [("table", 37, "TABLE"), ("formula", 19, "SPAN")]:
    record, value = driver.call(args.exe, "mobile_" + name + "_position", ["eval", "--stdin"], f"""
(() => {{
 const el = document.querySelectorAll('.vp-doc table, .vp-doc pre, .vp-doc .katex-display')[{index}];
 if (el?.tagName !== '{tag}' || innerWidth !== 390) throw Error('Observed mobile target changed');
 el.scrollIntoView({{block:'center',behavior:'instant'}});
 return {{tag:el.tagName,width:el.clientWidth,scrollWidth:el.scrollWidth,text:el.textContent}};
}})()
""", emit=False)
    assert record["exit_code"] == 0
    record, _ = driver.call(args.exe, "mobile_" + name + "_screenshot",
                           ["screenshot", f"research/screenshots/application-index-mobile-{name}.png"], emit=False)
    assert record["exit_code"] == 0
for label, command, script in [
    ("final_page_state", ["eval", "--stdin"], Path("research/browser-index-inventory.js").read_text(encoding="utf-8")),
    ("final_errors", ["errors"], None),
    ("final_console", ["console"], None),
    ("review_session_closed", ["close"], None),
]:
    record, value = driver.call(args.exe, label, command, script, emit=False)
    assert record["exit_code"] == 0
    if label in {"final_errors", "final_console"}:
        assert not value, value
print("Captured the observed mobile table/formula; final console/page errors empty; session closed.")
