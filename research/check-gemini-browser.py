"""Six live browser pages; actual summary clicks plus DOM/layout inspection."""
from pathlib import Path
import json
import subprocess
ROOT=Path(__file__).resolve().parents[1]
PAGES=['models/gemini','papers/gemini-1','papers/gemini-1-5','papers/gemini-2-5','papers/gemini-3','labs/gemini']

def ab(*args,stdin=None):
    r=subprocess.run(['npx.cmd','--yes','agent-browser@0.38.1','--session','llm0-qa',*args],
        input=stdin,capture_output=True,text=True,encoding='utf-8',cwd=ROOT)
    assert r.returncode==0,r.stderr+r.stdout
    return r.stdout.strip()

rows=[]
for page in PAGES:
    ab('open','http://127.0.0.1:4208/llm-from-zero/zh-cn/'+page+'.html')
    count=ab('eval','--stdin',stdin="(() => {const ds=[...document.querySelectorAll('.vp-doc details')];for(const d of ds){if(d.open)d.querySelector('summary').click();d.querySelector('summary').click();}return ds.filter(d=>d.open).length;})()")
    record=json.loads(ab('eval','--stdin',stdin=(ROOT/'research/browser-article-check.js').read_text(encoding='utf-8')))
    record['summary_clicks_opened']=int(count)
    ab('screenshot',str(ROOT/('research/screenshots/review-'+page.replace('/','-')+'-mobile.png')))
    rows.append(record)
with (ROOT/'research/gemini-browser-pass1.json').open('x',encoding='utf-8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(rows,ensure_ascii=False,indent=2))
