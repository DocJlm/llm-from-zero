from pathlib import Path
from urllib.request import build_opener,ProxyHandler
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;op=build_opener(ProxyHandler({}));base='http://127.0.0.1:4222/llm-from-zero';pages=[]
for slug,markers in [('models/seed-code',['Stable-DiffCoder怎样','data-seed-code-filter']),('papers/stable-diffcoder',['data-stable-mask','data-stable-cache','81/256'])]:
    with op.open(base+'/zh-cn/'+slug,timeout=30) as r:assert r.status==200;b=r.read()
    s=b.decode('utf-8');assert s.count('class="check-question"')==6 and 'katex-error' not in s
    for text in markers:assert text in s,(slug,text)
    pages.append({'slug':slug,'bytes':len(b),'SSR_defaults_present':True})
p=json.loads((D/'package-check.json').read_bytes())
with op.open(base+'/labs/stable-diffcoder/stable-block-companion-v1.zip',timeout=30) as r:b=r.read()
assert len(b)==p['zip_bytes'] and hashlib.sha256(b).hexdigest()==p['zip_sha256']
assert b==(R/'output/playwright/stable-diffcoder-formal-v1/downloaded-source.zip').read_bytes()
(D/'served-check.json').write_text(json.dumps({'passed':True,'pages':pages,'zip_sha256':p['zip_sha256'],'browser_download_equal':True},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n');print('2 SSR pages, 12 answers, HTTP and browser package identity checked')
