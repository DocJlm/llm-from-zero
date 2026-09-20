"""Page-level browser checks through the agent-browser CLI."""
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PAGES = ['models/gemma-history','papers/gemma-1','papers/gemma-2','papers/gemma-3','labs/gemma-history',
         'course/08-data-pretraining/data-mixtures','course/08-data-pretraining/sequence-packing']
def ab(*args,stdin=None):
    r = subprocess.run(['npx.cmd','--yes','agent-browser@0.38.1','--session','llm0-qa',*args],
                       input=stdin,capture_output=True,text=True,encoding='utf-8',cwd=ROOT)
    assert r.returncode == 0, r.stderr+r.stdout
    return r.stdout.strip()

results = []
check = (ROOT/'research/browser-article-check.js').read_text(encoding='utf-8')
for page in PAGES:
    ab('open','http://127.0.0.1:4205/llm-from-zero/zh-cn/'+page+'.html')
    # Invoke each actual summary click, then inspect rendered answers and math.
    clicked = ab('eval','--stdin',stdin="(() => {const ds=[...document.querySelectorAll('.vp-doc details')]; for(const d of ds){if(d.open)d.querySelector('summary').click();d.querySelector('summary').click();} return ds.filter(d=>d.open).length;})()")
    result = json.loads(ab('eval','--stdin',stdin=check))
    result['summary_clicks_opened'] = int(clicked)
    name = page.replace('/','-')
    ab('screenshot',str(ROOT/f'research/screenshots/review-{name}-mobile.png'))
    results.append(result)
dest = ROOT/('research/gemma-packing-browser-'+(sys.argv[1] if len(sys.argv)>1 else 'pass1')+'.json')
dest.write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(results,ensure_ascii=False,indent=2))
