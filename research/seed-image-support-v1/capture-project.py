from pathlib import Path
from html.parser import HTMLParser
from urllib.request import build_opener, ProxyHandler, Request
from urllib.parse import urljoin
import datetime, hashlib, json
R=Path(__file__).resolve().parents[2]; D=Path(__file__).resolve().parent
C=R/'.references'/D.name/'pages'; URL='https://hyper-bagel.github.io/'
class Page(HTMLParser):
    def __init__(self): super().__init__(); self.skip=0; self.text=[]; self.links=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ('head','script','style'): self.skip+=1
        if self.skip: return
        if tag in ('div','p','h1','h2','h3','li','br','section'): self.text.append('\n')
        if tag=='a' and a.get('href'): self.links.append(urljoin(URL,a['href']))
    def handle_endtag(self,tag):
        if tag in ('head','script','style'): self.skip=max(0,self.skip-1)
        if not self.skip and tag in ('div','p','h1','h2','h3','li','section'): self.text.append('\n')
    def handle_data(self,s):
        if not self.skip: self.text.append(s)
with build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'})).open(Request(URL,headers={'User-Agent':'llm-from-zero-primary-audit'}),timeout=55) as response:
    raw=response.read(); resolved=response.url
p=Page(); p.feed(raw.decode('utf-8'))
body='\n'.join(s.strip() for s in ''.join(p.text).splitlines() if s.strip())+'\n'
rows=[]
for suffix,payload,kind in [('html',raw,'HTML'),('txt',body.encode(),'derived_page_text'),
  ('links.json',(json.dumps(sorted(set(p.links)),indent=2)+'\n').encode(),'derived_links')]:
    path=C/('hyper-bagel-project.'+suffix)
    with path.open('xb') as f: f.write(payload)
    rows.append({'path':path.relative_to(R).as_posix(),'kind':kind,'bytes':len(payload),
      'sha256':hashlib.sha256(payload).hexdigest(),'url':resolved,'requested_url':URL})
with (D/'project-acquisition.json').open('x',encoding='utf-8') as f:
    json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':rows,
      'web_media_viewed':False,'acquisition_reading_credit':0},f,indent=2);f.write('\n')
print(body)
print(json.dumps({'links':sorted(set(p.links)), 'lines':len(body.splitlines())}))
