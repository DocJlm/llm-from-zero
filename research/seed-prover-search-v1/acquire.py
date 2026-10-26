from pathlib import Path
from html.parser import HTMLParser
from urllib.request import build_opener,ProxyHandler,Request
from urllib.parse import urljoin
import json,hashlib,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[]
class Page(HTMLParser):
    def __init__(self):super().__init__();self.skip=0;self.text=[];self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('head','script','style'):self.skip+=1
        if self.skip:return
        if tag in ('p','div','li','h1','h2','h3','br'):self.text.append('\n')
        if tag=='a' and dict(attrs).get('href'):self.links.append(dict(attrs)['href'])
    def handle_endtag(self,tag):
        if tag in ('head','script','style'):self.skip=max(0,self.skip-1)
        if not self.skip and tag in ('p','div','li','h1','h2','h3'):self.text.append('\n')
    def handle_data(self,data):
        if not self.skip:self.text.append(data)
def save(rel,data,url,kind):
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(data)
    row={'path':p.relative_to(R).as_posix(),'url':url,'kind':kind,'bytes':len(data),
         'sha256':hashlib.sha256(data).hexdigest(),'reading_state_at_acquisition':'unread'}
    rows.append(row)
    with (D/'acquisition-progress.jsonl').open('a',encoding='utf-8',newline='\n') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    print(rel,len(data),flush=True)
def fetch(rel,url,kind):
    with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=55) as response:data=response.read();url=response.url
    if kind=='PDF':assert data.startswith(b'%PDF')
    save(rel,data,url,kind)
    if kind=='HTML':
        p=Page();p.feed(data.decode('utf-8'))
        text='\n'.join(x.strip() for x in ''.join(p.text).splitlines() if x.strip())+'\n'
        save(rel.replace('.html','.txt'),text.encode('utf-8'),url,'derived_text')
        save(rel.replace('.html','-links.json'),(json.dumps(sorted({urljoin(url,x) for x in p.links}),indent=2)+'\n').encode(),url,'derived_links')
for name,ident in [('bfs-v3','2502.03438v3'),('delta-v1','2507.15225v1'),('bfs2-v2','2509.06493v2')]:
    fetch('pages/'+name+'.html','https://arxiv.org/abs/'+ident,'HTML')
    fetch('papers/'+name+'.pdf','https://arxiv.org/pdf/'+ident,'PDF')
fetch('pages/bfs-blog.html','https://seed.bytedance.com/en/blog/seed-research-new-sota-in-formal-mathematical-reasoning-bfs-prover-model-now-open-sourced','HTML')
with (D/'acquisition.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
               'files':rows,'full_reading_credit':0,'model_calls':0},f,ensure_ascii=False,indent=2);f.write('\n')
