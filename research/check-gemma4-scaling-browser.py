"""Five local chapter pages; open the browser separately before this script on Windows."""
from pathlib import Path
import json
import subprocess
import argparse
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--port',type=int,default=4210)
parser.add_argument('--label',default='pass1')
args=parser.parse_args()
assert args.label.replace('-','').isalnum()
pages=['models/gemma-4','papers/gemma-4','labs/gemma-4',
       'course/09-modern-architectures/architecture-budgets','course/09-modern-architectures/scaling-laws']
def ab(*items,stdin=None):
    r=subprocess.run(['npx.cmd','--yes','agent-browser@0.38.1','--session','llm0-qa',*items],input=stdin,capture_output=True,text=True,encoding='utf-8',cwd=ROOT,timeout=45)
    assert r.returncode==0,r.stderr+r.stdout
    return r.stdout.strip()
ab('set','viewport','390','844')
rows=[]
for page in pages:
    ab('open',f'http://127.0.0.1:{args.port}/llm-from-zero/zh-cn/{page}.html')
    count=int(ab('eval','--stdin',stdin="(() => {const ds=[...document.querySelectorAll('.vp-doc details')];for(const d of ds){if(d.open)d.querySelector('summary').click();d.querySelector('summary').click();}return ds.filter(d=>d.open).length;})()"))
    row=json.loads(ab('eval','--stdin',stdin=(ROOT/'research/browser-article-check.js').read_text(encoding='utf-8')))
    row['summary_clicks_opened']=count
    row['unrendered_dollars']=json.loads(ab('eval','--stdin',stdin='(() => {const w=document.createTreeWalker(document.querySelector(".vp-doc"),NodeFilter.SHOW_TEXT);const a=[];let n;while(n=w.nextNode()){if(n.textContent.includes("$")&&!n.parentElement.closest("pre,code,.katex"))a.push(n.textContent);}return a;})()'))
    ab('screenshot',str(ROOT/f'research/screenshots/review-{page.replace("/","-")}-{args.label}-mobile.png'))
    rows.append(row)
    print(page, 'wide formulas:', len(row['wideMath']),flush=True)
with (ROOT/f'research/gemma4-scaling-browser-{args.label}.json').open('x',encoding='utf-8') as f:
    json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(rows,ensure_ascii=False,indent=2))
