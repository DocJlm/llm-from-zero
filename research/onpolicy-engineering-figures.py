"""Freeze original figure assets referenced by official HTML; no image changes."""
from pathlib import Path
from urllib.parse import urljoin
import urllib.request
import hashlib
import json
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/onpolicy-engineering'
url='https://thinkingmachines.ai/blog/on-policy-distillation/'
page=BASE/'blog-2026-09-20.html'
soup=BeautifulSoup(page.read_bytes(),'html.parser')
records=[]
for tag in soup.select('main img'):
    src=urljoin(url,tag['src'])
    name=src.rsplit('/',1)[-1]
    path=BASE/'figures'/name
    path.parent.mkdir(parents=True,exist_ok=True)
    request=urllib.request.Request(src,headers={'User-Agent':'Mozilla/5.0 (source research; no API calls)'})
    with urllib.request.urlopen(request,timeout=45) as response: data=response.read()
    with path.open('xb') as f:f.write(data)
    records.append({'url':src,'path':path.relative_to(ROOT).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
        'role':'cover' if name=='distillation-cover.svg' else 'body figure',
        'status':'acquired_not_yet_visually_verified'})
out=ROOT/'research/manifests/onpolicy-engineering-figures.json'
with out.open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'schema':'onpolicy-official-figure-assets-v1','source_html_sha256':hashlib.sha256(page.read_bytes()).hexdigest(),
      'method':'read-only retrieval of original URLs explicitly referenced by fixed HTML; no content editing','figures':records},f,ensure_ascii=False,indent=2)
    f.write('\n')
print(len(records))
