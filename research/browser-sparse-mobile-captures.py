"""Capture live-observed mobile targets, then close only this review session."""
import argparse
import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location("driver",Path(__file__).with_name("browser-sparse-driver.py"))
driver=importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser=argparse.ArgumentParser()
parser.add_argument("--exe",required=True)
args=parser.parse_args()
for name,index,tag,contains in [("table",42,"TABLE","learner修改前"),("formula",30,"SPAN","score")]:
    record,value=driver.call(args.exe,"mobile_"+name+"_position",["eval","--stdin"],f"""
(() => {{
 const el=document.querySelectorAll('.vp-doc table, .vp-doc pre, .vp-doc .katex-display')[{index}];
 if (el?.tagName!=='{tag}' || innerWidth!==390 || !el.textContent.includes('{contains}'))
   throw Error('Observed mobile target changed');
 el.scrollIntoView({{block:'center',behavior:'instant'}});
 return {{tag:el.tagName,width:el.clientWidth,scrollWidth:el.scrollWidth,text:el.textContent}};
}})()
""",emit=False)
    assert record["exit_code"]==0,record
    record,_=driver.call(args.exe,"mobile_"+name+"_screenshot",
                        ["screenshot",f"research/screenshots/application-sparse-mobile-{name}.png"],emit=False)
    assert record["exit_code"]==0,record
for label,command,script in [
    ("final_page_state",["eval","--stdin"],Path("research/browser-sparse-inventory.js").read_text(encoding="utf-8")),
    ("final_errors",["errors"],None),("final_console",["console"],None),
    ("review_session_closed",["close"],None),
]:
    record,value=driver.call(args.exe,label,command,script,emit=False)
    assert record["exit_code"]==0,record
    if label in {"final_errors","final_console"}:
        assert not value,value
    if label=="final_page_state":
        assert value["mathCount"]==value["displayMath"]==26
        assert not value["badMath"] and not value["mathErrors"] and not value["overlays"]
        assert value["rootWidth"]==value["rootScrollWidth"] and all(a["open"] for a in value["answers"])
print("Captured mobile permission table and BM25 formula; final errors/console empty; sparse1506 closed.")
