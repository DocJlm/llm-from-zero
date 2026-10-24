from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlsplit,unquote
from html.parser import HTMLParser
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;BASE='http://127.0.0.1:4210';PREFIX='/llm-from-zero'
class Document(HTMLParser):
    def __init__(self,text):super().__init__();self.ids=set();self.links=[];self.feed(text)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.add(a['id'])
        if tag=='a' and a.get('href','').startswith(PREFIX+'/'):self.links.append(a['href'])
cache={}
def fetch(path):
    if path not in cache:
        with urlopen(BASE+path,timeout=30) as response:cache[path]=(response.status,response.read())
        assert cache[path][0]==200,path
    return cache[path][1]
assets=[]
for row in json.loads((D/'published-assets.json').read_bytes()):
    p=R/row['path'];href=PREFIX+'/'+p.relative_to(R/'docs/public').as_posix();data=fetch(href);assert data==p.read_bytes() and hashlib.sha256(data).hexdigest()==row['sha256'];assets.append({'href':href,'bytes':len(data),'sha256':row['sha256']})
links=[]
for page in ['models/hunyuan-ocr','papers/hunyuan-ocr10','papers/hunyuan-ocr15','labs/faithful-cells']:
    doc=Document(fetch(PREFIX+'/zh-cn/'+page).decode())
    for href in sorted(set(doc.links)):
        parts=urlsplit(href);body=fetch(parts.path)
        if parts.fragment:assert unquote(parts.fragment) in Document(body.decode()).ids,(page,href)
        links.append({'from':page,'href':href,'status':200,'fragment_exists':bool(parts.fragment)})
for row in json.loads((D/'backlink-insertions.json').read_bytes()):
    relative=row['path'].removeprefix('docs').removesuffix('.md').removesuffix('index');body=fetch(PREFIX+relative).decode();assert 'hunyuan-ocr' in body or 'faithful-cells' in body
result={'passed':True,'assets':assets,'checksums_verified':len(assets),'new_page_links':links,'new_page_link_checks':len(links),'unique_HTTP_paths':len(cache),'additional_backlink_pages':9}
with (D/'http-check-v1.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in result.items() if k not in ['assets','new_page_links']})
