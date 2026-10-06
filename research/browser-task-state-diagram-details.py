"""Capture source fallback and the previously off-screen diagram branch."""
import argparse
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-task-state-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser = argparse.ArgumentParser()
parser.add_argument("--exe", required=True)
args = parser.parse_args()
def run(label, cmd, script=None):
    rec, value = driver.call(args.exe, label, cmd, script)
    assert rec["exit_code"] == 0
    return value

source = run("mobile_source_position", ["eval", "--stdin"], """(() => {
 const d=document.querySelector('.vp-doc .diagram-source');
 if(!d.open || innerWidth!==390) throw Error('Expected observed open mobile source');
 d.scrollIntoView({block:'start',behavior:'instant'}); window.scrollBy(0,-110);
 return {open:d.open,source:d.querySelector('code').textContent};
})()""")
run("mobile_source_screenshot", ["screenshot", "research/application-task-state-mobile-source.png"])
run("diagram_right_viewport", ["set", "viewport", "1440", "1000"])
focus = run("diagram_right_focus", ["eval", "--stdin"], """(() => {
 const el=document.querySelector('.vp-doc .diagram-scroll');
 el.scrollIntoView({block:'start',behavior:'instant'}); window.scrollBy(0,-95);
 el.focus();
 return {focused:document.activeElement===el,width:el.clientWidth,scrollWidth:el.scrollWidth,left:el.scrollLeft};
})()""")
assert focus["focused"]
run("diagram_right_end", ["press", "End"])
after = run("diagram_right_after", ["eval", "--stdin"], """(() => {
 const el=document.querySelector('.vp-doc .diagram-scroll');
 return {left:el.scrollLeft,width:el.clientWidth,scrollWidth:el.scrollWidth};
})()""")
# End may scroll the page instead on some platforms; do not relabel it as horizontal proof.
if after["left"] < after["scrollWidth"] - after["width"] - 1:
    run("diagram_right_display_position", ["eval", "--stdin"], """(() => {
 const el=document.querySelector('.vp-doc .diagram-scroll');
 el.scrollLeft=el.scrollWidth; el.scrollIntoView({block:'start',behavior:'instant'});
 window.scrollBy(0,-95); return el.scrollLeft;
})()""")
run("desktop_diagram_right_screenshot", ["screenshot", "research/application-task-state-desktop-diagram-right.png"])
# Extra overlapping desktop views cover the middle of the wide observed SVG.
# These are explicit display positioning, not additional keyboard claims.
for index, fraction in enumerate([0.85, 1.7], 1):
    run(f"diagram_middle_{index}_position", ["eval", "--stdin"], """(() => {
 const el=document.querySelector('.vp-doc .diagram-scroll');
 el.scrollLeft=el.clientWidth*%s;
 el.scrollIntoView({block:'start',behavior:'instant'}); window.scrollBy(0,-95);
 return {left:el.scrollLeft,width:el.clientWidth,scrollWidth:el.scrollWidth};
})()""" % fraction)
    run(f"desktop_diagram_middle_{index}_screenshot", ["screenshot", f"research/application-task-state-desktop-diagram-middle-{index}.png"])
run("final_errors", ["errors"])
run("final_console", ["console"])
run("browser_closed", ["close"])
run("after_close_sessions", ["session", "list"])
