"""Inspect the five newly integrated pages through a real browser."""
from pathlib import Path
import json
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
PAGES=['models/gemma-3n','papers/gemma-3n','labs/gemma-3n',
       'course/08-data-pretraining/training-stability','course/08-data-pretraining/continued-pretraining']

def ab(*args,stdin=None):
    r=subprocess.run(['npx.cmd','--yes','agent-browser@0.38.1','--session','llm0-qa',*args],
        input=stdin,capture_output=True,text=True,encoding='utf-8',cwd=ROOT)
    assert r.returncode==0,r.stderr+r.stdout
    return r.stdout.strip()

rows=[]
for page in PAGES:
    ab('open','http://127.0.0.1:4207/llm-from-zero/zh-cn/'+page+'.html')
    clicks=ab('eval','--stdin',stdin="(() => {const ds=[...document.querySelectorAll('.vp-doc details')];for(const d of ds){if(d.open)d.querySelector('summary').click();d.querySelector('summary').click();}return ds.filter(d=>d.open).length;})()")
    record=json.loads(ab('eval','--stdin',stdin=(ROOT/'research/browser-article-check.js').read_text(encoding='utf-8')))
    record['summary_clicks_opened']=int(clicks)
    ab('screenshot',str(ROOT/('research/screenshots/review-'+page.replace('/','-')+'-mobile.png')))
    rows.append(record)
destination=ROOT/('research/gemma3n-stability-browser-'+(sys.argv[1] if len(sys.argv)>1 else 'pass1')+'.json')
destination.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(rows,ensure_ascii=False,indent=2))
