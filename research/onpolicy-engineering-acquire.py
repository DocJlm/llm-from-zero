"""Acquire fixed official article HTML and preserve the inherited copy; no API training."""
from pathlib import Path
import hashlib
import json
import urllib.request
from urllib.parse import urljoin
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.references/onpolicy-engineering'
DEST.mkdir(parents=True,exist_ok=True)
records=[]
def identity(path):
    b=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
inherited=ROOT/'.references/distillation-primary/engineering/thinkingmachines-on-policy-distillation.html'
copy=DEST/'blog-inherited.html'
with copy.open('xb') as f: f.write(inherited.read_bytes())
records.append({'role':'inherited snapshot copy, original untouched','original':identity(inherited),'copy':identity(copy)})
for name,url,selector in [
    ('blog','https://thinkingmachines.ai/blog/on-policy-distillation/','article'),
    ('recipe','https://tinker-docs.thinkingmachines.ai/cookbook/recipes/distillation/','article')]:
    request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (source research; no API calls)'})
    with urllib.request.urlopen(request,timeout=45) as response:
        b=response.read()
        response_url=response.url
        headers={k:v for k,v in response.headers.items() if k.lower() in {'date','etag','last-modified','content-type'}}
    path=DEST/f'{name}-2026-09-20.html'
    with path.open('xb') as f: f.write(b)
    soup=BeautifulSoup(b,'html.parser')
    article=soup.select_one(selector)
    assert article is not None, name
    for ignored in article.select('script,style'): ignored.decompose()
    plain=article.get_text('\n',strip=True)
    txt=DEST/f'{name}-2026-09-20.txt'
    with txt.open('x',encoding='utf-8',newline='\n') as f: f.write(plain+'\n')
    img=[{'src':urljoin(url,i.get('src','')),'alt':i.get('alt',''),'title':i.get('title','')} for i in article.select('img')]
    records.append({'role':name,'url':url,'resolved_url':response_url,'response_headers':headers,
        'html':identity(path),'text':identity(txt),'images':img,'tables':len(article.select('table')),
        'reading_status_at_acquisition':'acquired not yet full read','inherited_html_equal':b==inherited.read_bytes() if name=='blog' else None})
out=ROOT/'research/manifests/onpolicy-engineering-web-acquisition.json'
with out.open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'schema':'onpolicy-official-web-acquisition-v1','date':'2026-09-20','records':records},f,ensure_ascii=False,indent=2)
    f.write('\n')
print(json.dumps([{'role':r['role'],'images':len(r.get('images',[])),'tables':r.get('tables'),'equal':r.get('inherited_html_equal')} for r in records],ensure_ascii=False))
