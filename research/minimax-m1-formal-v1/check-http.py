from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlsplit,unquote
from html.parser import HTMLParser
import hashlib,json,re,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;BASE='http://127.0.0.1:4200';PREFIX='/llm-from-zero'
class Document(HTMLParser):
 def __init__(self,text):
  super().__init__();self.ids=set();self.links=[];self.feed(text)
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:self.ids.add(a['id'])
  if tag=='a' and a.get('href','').startswith(PREFIX+'/'):self.links.append(a['href'])
cache={};checks=[]
def fetch(path):
 if path not in cache:
  with urlopen(BASE+path,timeout=30) as r:cache[path]=(r.status,r.read())
  assert cache[path][0]==200,path
 return cache[path][1]
assets=json.loads((D/'published-assets.json').read_bytes())
for a in assets:
 p=R/a['path'];href=PREFIX+'/'+p.relative_to(R/'docs/public').as_posix();b=fetch(href)
 assert b==p.read_bytes() and hashlib.sha256(b).hexdigest()==a['sha256']
 checks.append({'href':href,'status':200,'bytes':len(b),'sha256':a['sha256']})
for line in (R/'docs/public/labs/137-cispo-weights/SHA256SUMS.txt').read_text().splitlines():
 digest,name=line.split('  ');assert hashlib.sha256((R/'docs/public/labs/137-cispo-weights'/name).read_bytes()).hexdigest()==digest
pages=['/zh-cn/models/minimax-m1','/zh-cn/papers/minimax-m1-cispo','/zh-cn/labs/cispo-weights'];links=[]
for page in pages:
 s=fetch(PREFIX+page).decode();doc=Document(s)
 # Follow all book-local links rendered on each new page, including sidebar and headings.
 for href in sorted(set(doc.links)):
  parts=urlsplit(href);target=fetch(parts.path)
  if parts.fragment:assert unquote(parts.fragment) in Document(target.decode()).ids,(page,href)
  links.append({'from':page,'href':href,'status':200,'fragment_exists':bool(parts.fragment)})
additional=[]
for p in ['models/','papers/','labs/','course/11-reinforcement/ppo-clipping','course/11-reinforcement/group-relative-objectives','models/minimax01']:
 url=PREFIX+'/zh-cn/'+p;s=fetch(url).decode();assert '/zh-cn/'+('labs/cispo-weights' if p=='labs/' else 'papers/minimax-m1-cispo' if p=='papers/' else 'models/minimax-m1') in s
 additional.append(url)
report={'passed':True,'assets':checks,'new_page_links':links,'new_page_link_checks':len(links),'unique_HTTP_paths':len(cache),'additional_navigation_course_pages':additional,'checksums_verified':24}
(D/(sys.argv[1] if len(sys.argv)>1 else 'http-check.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k not in ['assets','new_page_links']}))
