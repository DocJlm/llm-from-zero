"""Capture the visible 1513 article and check its actual DOM at one viewport."""
import argparse
import importlib.util
import json
from pathlib import Path

spec=importlib.util.spec_from_file_location("driver",Path(__file__).with_name("browser-boundaries-driver.py"))
driver=importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser=argparse.ArgumentParser()
parser.add_argument("--exe",required=True)
parser.add_argument("--phase",choices=["desktop","mobile"],required=True)
args=parser.parse_args()
def run(label,command,script=None):
    rec,value=driver.call(args.exe,args.phase+"_"+label,command,script)
    assert rec["exit_code"]==0
    return value
width,height=(1440,1000) if args.phase=="desktop" else (390,844)
run("viewport",["set","viewport",str(width),str(height)])
run("ready",["wait","--load","networkidle"])
run("top",["eval","--stdin"],"window.scrollTo({top:0,behavior:'instant'}); location.href")
run("snapshot",["snapshot","-i"])
inventory=run("closed_inventory",["eval","--stdin"],Path("research/browser-boundaries-inventory.js").read_text(encoding="utf-8"))
assert inventory["url"].split("#")[0].endswith("/15-applications/untrusted-data-and-permissions")
assert inventory["viewport"]==[width,height]
# Desktop vertical scrollbars occupy layout width; compare root with root.
assert inventory["rootWidth"]==inventory["rootScrollWidth"]<=width
assert inventory["mathCount"]==69 and not inventory["badMath"] and not inventory["mathErrors"]
assert len(inventory["answers"])==6 and not inventory["overlays"]
run("intro_screenshot",["screenshot","research/application-boundaries-"+args.phase+"-intro.png"])
run("errors",["errors"])
run("console",["console"])
print(json.dumps({"phase":args.phase,"initial_render_passed":True,"wide_containers":len(inventory["wide"])}))
