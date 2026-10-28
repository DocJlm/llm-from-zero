import datetime,hashlib,json,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests
from html.parser import HTMLParser
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references'/D.name
def get(spec):
 url,p,kind=spec
 s=requests.Session();s.trust_env=False;s.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
 r=s.get(url,timeout=55);r.raise_for_status();b=r.content;assert len(b)<10*1024*1024
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():assert p.read_bytes()==b
 else:p.write_bytes(b)
 return dict(path=p.relative_to(R).as_posix(),url=url,final_url=r.url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),kind=kind,retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),reading_credit_at_acquisition=0)
specs=[]
for repo in ['Mistral-Large-3-675B-Instruct-2512','Mistral-Small-4-119B-2603','Mistral-Medium-3.5-128B']:
 p=S/'hf'/repo;meta=json.loads((p/'metadata.json').read_text('utf8'))
 for i,url in enumerate(re.findall(r'!\[[^\]]*\]\((https://[^)]+)\)',(p/'README.md').read_text('utf8')),1):
  if url.startswith('https://huggingface.co/mistralai/'+repo+'/resolve/main/'):
   filename=url.split('/resolve/main/')[1];assert filename in {x['rfilename'] for x in meta['siblings']}
   url=url.replace('/resolve/main/','/resolve/'+meta['sha']+'/')
  specs.append((url,S/'card-figures'/repo/f'{i:02d}.png','card_figure_original'))
fix='https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/commit/c4be198050fb5789774a55b92ed697becfbf20ae'
specs.append((fix,S/'medium-config-fix.html','commit_diff_page'))
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(get,specs))
class Visible(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.text=[]
 def handle_starttag(self,tag,attrs):
  if tag in ['script','style']:self.skip+=1
 def handle_endtag(self,tag):
  if tag in ['script','style']:self.skip-=1
 def handle_data(self,data):
  if not self.skip and data.strip():self.text.append(data.strip())
parser=Visible();parser.feed((S/'medium-config-fix.html').read_text('utf8'))
plain='\n'.join(parser.text);p=S/'medium-config-fix.txt';p.write_text(plain,'utf8')
rows.append(dict(path=p.relative_to(R).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),kind='derived_commit_visible_text',url=fix,reading_credit_at_acquisition=0))
(D/'card-supplement-acquired.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({'images':len(specs)-1,'commit_page':1,'reading_credit':0}))
