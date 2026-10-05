"""Record the first live desktop check; defer closed-answer math dimensions."""
import argparse
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-dense-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser = argparse.ArgumentParser()
parser.add_argument("--exe", required=True)
args = parser.parse_args()


def run(label, command, script=None):
    rec, value = driver.call(args.exe, label, command, script)
    assert rec["exit_code"] == 0, rec
    return value


run("desktop_viewport", ["set", "viewport", "1440", "1000"])
run("initial_loaded", ["wait", "--load", "networkidle"])
snapshot = run("initial_snapshot", ["snapshot", "-i"])
inventory = run("gutcheck_closed_inventory", ["eval", "--stdin"], Path("research/browser-dense-inventory.js").read_text(encoding="utf-8"))
errors = run("initial_errors", ["errors"])
console = run("initial_console", ["console"])
run("desktop_top", ["screenshot", "research/screenshots/application-dense-desktop-top.png"])
assert inventory["url"].endswith("/15-applications/retrieval-vectors")
assert "怎样把问题和段落变成可比较的向量" in inventory["h1"]
assert inventory["rootWidth"] == inventory["rootScrollWidth"]
assert not inventory["overlays"] and not errors and not console
assert 'button "搜索教程"' in snapshot and 'button "收藏本篇"' in snapshot
result = {"passed": True, "scope": "Initial live desktop load only; answer/math, navigation and visual screenshot review still pending.", "url": inventory["url"], "viewport": inventory["viewport"]}
with Path("research/application-dense-preview-gutcheck.json").open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(result, stream, ensure_ascii=False, indent=2)
    stream.write("\n")
