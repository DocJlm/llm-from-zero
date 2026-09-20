"""Record the already-selected desktop dark page and leave an inspectable screenshot."""
from pathlib import Path
import json
import subprocess
ROOT=Path(__file__).resolve().parents[1]
def ab(*args,stdin=None):
    r=subprocess.run(['npx.cmd','--yes','agent-browser@0.38.1','--session','llm0-qa',*args],input=stdin,capture_output=True,text=True,encoding='utf-8',cwd=ROOT)
    assert r.returncode==0,r.stderr+r.stdout
    return r.stdout.strip()
record=json.loads(ab('eval','--stdin',stdin=(ROOT/'research/browser-article-check.js').read_text(encoding='utf-8')))
record['dark']=json.loads(ab('eval','document.documentElement.classList.contains("dark")'))
assert record['viewport']==1440 and record['dark']
assert not record['mathErrors'] and not record['wideMath']
ab('screenshot',str(ROOT/'research/screenshots/review-gemini-3-desktop-dark.png'))
with (ROOT/'research/gemini-browser-desktop.json').open('x',encoding='utf-8') as f:
    json.dump(record,f,ensure_ascii=False,indent=2); f.write('\n')
print(json.dumps(record,ensure_ascii=False))
