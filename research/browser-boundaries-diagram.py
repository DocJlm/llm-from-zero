"""Inspect actual SVG and open its source with a native keyboard event."""
import argparse
import importlib.util
import json
import re
from pathlib import Path

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-boundaries-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser = argparse.ArgumentParser()
parser.add_argument("--exe", required=True)
parser.add_argument("--phase", choices=["desktop", "mobile"], required=True)
args = parser.parse_args()
def run(label, command, stdin=None):
    record, value = driver.call(args.exe, args.phase + "_diagram_" + label, command, stdin)
    assert record["exit_code"] == 0
    return value

run("ready", ["wait", ".teaching-diagram .diagram-scroll svg"])
before = run("source_focus", ["eval", "--stdin"], """(() => {
 const diagrams=[...document.querySelectorAll('.vp-doc .teaching-diagram')];
 if(diagrams.length!==1) throw Error('Expected one diagram');
 const diagram=diagrams[0], svg=diagram.querySelector('.diagram-scroll svg');
 const details=diagram.querySelector('.diagram-source'), summary=details.querySelector('summary');
 summary.scrollIntoView({block:'center',behavior:'instant'}); summary.focus();
 return {url:location.href,svg:!!svg,svgWidth:svg.getBoundingClientRect().width,
   svgHeight:svg.getBoundingClientRect().height,svgText:svg.textContent,
   nodeLabels:[...svg.querySelectorAll('.nodeLabel')].map(x=>x.textContent),
   svgError:!!svg.querySelector('.error-icon,.error-text'),diagramError:diagram.textContent.includes('图暂时无法显示'),
   source:details.querySelector('code').textContent,open:details.open,focused:document.activeElement===summary};
})()""")
assert before["url"].split("#")[0].endswith("/15-applications/untrusted-data-and-permissions")
assert before["svg"] and before["svgWidth"] > 0 and before["svgHeight"] > 0
assert not before["svgError"] and not before["diagramError"] and before["focused"]
source = Path("docs/zh-cn/course/15-applications/untrusted-data-and-permissions.md").read_text(encoding="utf-8")
expected = re.search(r"```mermaid\n([\s\S]*?)\n```", source).group(1)
assert before["source"].strip() == expected.strip()
if before["open"]:
    run("source_close", ["press", "Space"])
run("source_open", ["press", "Space"])
after = run("source_after", ["eval", "--stdin"], """(() => {
 const d=document.querySelector('.vp-doc .diagram-source'),p=d.querySelector('pre');
 return {open:d.open,source:d.querySelector('code').textContent,width:p.clientWidth,height:p.clientHeight};
})()""")
assert after["open"] and after["width"] > 0 and after["height"] > 0
print(json.dumps({"phase":args.phase,"diagram_svg_and_source_passed":True,"source_chars":len(expected)},ensure_ascii=False))
