"""Local live mobile checks for three reviewed Gemma4 pages."""
from pathlib import Path
import json
import subprocess
ROOT=Path(__file__).resolve().parents[1]
def ab(*args,stdin=None):
    r=subprocess.run(['npx.cmd','--yes','agent-browser@0.38.1','--session','llm0-qa',*args],input=stdin,capture_output=True,text=True,encoding='utf-8',cwd=ROOT)
    assert r.returncode==0,r.stderr+r.stdout
    return r.stdout.strip()
ab('open','http://127.0.0.1:4209/llm-from-zero/zh-cn/models/gemma-4.html')
ab('set','viewport','390','844')
rows=[]
for section in ('models','papers','labs'):
    ab('open',f'http://127.0.0.1:4209/llm-from-zero/zh-cn/{section}/gemma-4.html')
    count=int(ab('eval','--stdin',stdin="(() => {const ds=[...document.querySelectorAll('.vp-doc details')];for(const d of ds){if(d.open)d.querySelector('summary').click();d.querySelector('summary').click();}return ds.filter(d=>d.open).length;})()"))
    row=json.loads(ab('eval','--stdin',stdin=(ROOT/'research/browser-article-check.js').read_text(encoding='utf-8')))
    row['summary_clicks_opened']=count
    ab('screenshot',str(ROOT/f'research/screenshots/review-{section}-gemma4-mobile.png'))
    rows.append(row)
with (ROOT/'research/gemma4-browser-pass1.json').open('x',encoding='utf-8') as f:
    json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(rows,ensure_ascii=False,indent=2))
