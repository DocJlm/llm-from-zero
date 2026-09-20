"""Check integrated course pages in the already started local browser session."""
from pathlib import Path
import json
import subprocess
import argparse
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--port',type=int,default=4280)
p.add_argument('--label',default='pass1')
p.add_argument('--width',type=int,default=390)
p.add_argument('--height',type=int,default=844)
p.add_argument('--page',choices=('request-lifecycle','prefill-and-decode','kv-cache','cache-allocation','serving-schedule'))
a=p.parse_args()
assert a.label.replace('-','').isalnum()
def ab(*items,stdin=None):
    r=subprocess.run(['npx.cmd','--yes','agent-browser@0.38.1','--session','llm0-qa',*items],input=stdin,capture_output=True,text=True,encoding='utf-8',cwd=ROOT,timeout=45)
    assert r.returncode==0,r.stderr+r.stdout
    return r.stdout.strip()
ab('set','viewport',str(a.width),str(a.height))
rows=[]
for name in tuple('course/13-inference-deployment/'+n for n in ((a.page,) if a.page else ('request-lifecycle','prefill-and-decode','kv-cache','cache-allocation','serving-schedule'))):
    ab('open',f'http://127.0.0.1:{a.port}/llm-from-zero/zh-cn/{name}.html')
    opened=int(ab('eval','--stdin',stdin='(() => {const ds=[...document.querySelectorAll(".vp-doc details:not(.diagram-source)")];for(const d of ds){if(d.open)d.querySelector("summary").click();d.querySelector("summary").click();}return ds.filter(d=>d.open).length;})()'))
    row=json.loads(ab('eval','--stdin',stdin=(ROOT/'research/browser-article-check.js').read_text(encoding='utf-8')))
    row['opened_by_summary_click']=opened
    row['exercise_answers']=int(ab('eval','--stdin',stdin='[...document.querySelectorAll(".vp-doc summary")].filter(s=>["展开详解","展开解答"].includes(s.textContent.trim())).length'))
    row['unrendered_dollars']=json.loads(ab('eval','--stdin',stdin='(() => {const w=document.createTreeWalker(document.querySelector(".vp-doc"),NodeFilter.SHOW_TEXT);const a=[];let n;while(n=w.nextNode()){if(n.textContent.includes("$")&&!n.parentElement.closest("pre,code,.katex"))a.push(n.textContent);}return a;})()'))
    device='mobile' if a.width<768 else 'desktop'
    ab('screenshot',str(ROOT/f'research/screenshots/review-{name.replace('/', '-')}-{a.label}-{device}.png'))
    rows.append(row)
    print(json.dumps(row,ensure_ascii=False),flush=True)
with (ROOT/f'research/inference-opening-browser-{a.label}.json').open('x',encoding='utf-8') as f:json.dump(rows,f,ensure_ascii=False,indent=2)
print(json.dumps(rows,ensure_ascii=False,indent=2))
