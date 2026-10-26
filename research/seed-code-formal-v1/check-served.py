from pathlib import Path
from urllib.request import build_opener,ProxyHandler
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;op=build_opener(ProxyHandler({}));base='http://127.0.0.1:4221/llm-from-zero';pages=[]
for slug,marker,defaults in [('models/seed-code','data-seed-code-filter',['176 / 704','50.0%','88 / 88']),('papers/seed-coder','data-seed-code-fim',['data-fim-middle','SPM']),('papers/seed-diffusion','data-seed-code-diffusion',['50 毫秒','512'])]:
    with op.open(base+'/zh-cn/'+slug,timeout=30) as r:assert r.status==200;b=r.read()
    s=b.decode('utf8');assert marker in s and s.count('class="check-question"')==6 and 'katex-error' not in s
    for v in defaults:assert v in s,(slug,v)
    pages.append({'slug':slug,'bytes':len(b),'SSR_defaults_present':True})
p=json.loads((D/'package.json').read_bytes())
with op.open(base+'/labs/seed-code/seed-code-companion-v1.zip',timeout=30) as r:b=r.read()
assert len(b)==p['bytes'] and hashlib.sha256(b).hexdigest()==p['sha256']
assert b==(R/'output/playwright/seed-code-formal-v1/downloaded-source.zip').read_bytes()
(D/'served-check.json').write_text(json.dumps({'passed':True,'pages':pages,'package_sha256':p['sha256'],'browser_download_equal':True},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print('3 SSR defaults, 18 answers, HTTP and browser package identity checked')
