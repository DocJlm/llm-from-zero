"""Capture already inventoried article fragments for visual inspection."""
import argparse
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-agent-control-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser = argparse.ArgumentParser()
parser.add_argument("--exe", required=True)
parser.add_argument("--phase", choices=["desktop", "mobile"], required=True)
args = parser.parse_args()

targets = [("response", ".vp-doc div.language-python", 0), ("diagram", ".vp-doc .teaching-diagram", 0)] if args.phase == "desktop" else [
    ("diagram", ".vp-doc .teaching-diagram", 0), ("formula", ".vp-doc .katex-display", 0), ("solution", ".vp-doc details:not(.diagram-source)", 1)]
for label, selector, index in targets:
    script = """(() => {
 const el = document.querySelectorAll('%s')[%d];
 if (!el || (el.tagName==='DETAILS' && !el.open)) throw Error('Observed fragment unavailable');
 el.scrollIntoView({block:'start',behavior:'instant'});
 window.scrollBy(0,-95);
 return {tag:el.tagName,text:el.textContent.slice(0,250),width:el.clientWidth,height:el.clientHeight};
})()""" % (selector, index)
    result, _ = driver.call(args.exe, args.phase + "_" + label + "_position", ["eval", "--stdin"], script)
    assert result["exit_code"] == 0
    result, _ = driver.call(args.exe, args.phase + "_" + label + "_screenshot",
                           ["screenshot", f"research/application-agent-control-{args.phase}-{label}.png"])
    assert result["exit_code"] == 0
