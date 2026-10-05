"""Verify the just-started production preview before further UI work."""
import argparse
import importlib.util
import json
from pathlib import Path

spec=importlib.util.spec_from_file_location("driver",Path(__file__).with_name("browser-sparse-driver.py"))
driver=importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser=argparse.ArgumentParser()
parser.add_argument("--exe",required=True)
args=parser.parse_args()


def run(label, command, script=None):
    record,value=driver.call(args.exe,label,command,script)
    assert record["exit_code"]==0,record
    return value


run("desktop_viewport",["set","viewport","1440","1000"])
run("initial_network_idle",["wait","--load","networkidle"])
run("initial_interactive_snapshot",["snapshot","-i","-C"])
run("desktop_top_screenshot",["screenshot","research/screenshots/application-sparse-desktop-top.png"])
errors=run("initial_errors",["errors"])
console=run("initial_console",["console"])
inventory=run("desktop_closed_inventory",["eval","--stdin"],Path("research/browser-sparse-inventory.js").read_text(encoding="utf-8"))
assert not errors and not console
assert inventory["url"].endswith("/15-applications/lexical-retrieval")
assert "先做一个不用神经网络的检索器" in inventory["h1"]
assert inventory["article"]["width"]>0 and inventory["article"]["height"]>0
assert not inventory["overlays"] and inventory["mathCount"]==26 and len(inventory["answers"])==6
assert inventory["rootWidth"]==inventory["rootScrollWidth"]
with Path("research/application-sparse-preview-gutcheck.json").open("x",encoding="utf-8",newline="\n") as stream:
    json.dump({"passed":True,"scope":"Initial live page, expected content/controls, no overlay or console/page errors.",
               "url":inventory["url"],"viewport":inventory["viewport"],"answers_initially_closed":all(not a["open"] for a in inventory["answers"]),
               "full_math_visibility":"pending actual opening of six answers"},stream,ensure_ascii=False,indent=2)
    stream.write("\n")
print("Preview gut-check passed; desktop screenshot ready for actual visual inspection.")
