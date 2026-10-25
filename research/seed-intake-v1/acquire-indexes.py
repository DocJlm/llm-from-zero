from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-intake-v1'
class Text(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.parts=[];self.links=[]
 def handle_starttag(self,tag,attrs):
  if tag in {'script','style','head'}:self.skip+=1
  if not self.skip and tag in {'h1','h2','h3','p','li','div','section','br'}:self.parts.append('\n')
  if not self.skip and tag=='a' and dict(attrs).get('href'):self.links.append(dict(attrs)['href'])
 def handle_endtag(self,tag):
  if tag in {'script','style','head'}:self.skip=max(0,self.skip-1)
  if not self.skip and tag in {'h1','h2','h3','p','li','div','section'}:self.parts.append('\n')
 def handle_data(self,text):
  if not self.skip:self.parts.append(text)
def save(name,raw,url,kind):
 p=C/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(raw)
 return {'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'kind':kind,'reading_status_at_acquisition':'not_read'}
def get(item):
 name,url,kind=item;opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
 with opener.open(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as response:raw=response.read()
 rows=[save(name,raw,url,kind)]
 if kind=='paper_pdf':assert raw.startswith(b'%PDF-')
 else:
  parser=Text();parser.feed(raw.decode('utf8'));text='\n'.join(line.strip() for line in ''.join(parser.parts).splitlines() if line.strip())+'\n'
  rows.append(save(name.removesuffix('.html')+'.txt',text.encode(),url,'derived_page_text'))
  rows.append(save(name.removesuffix('.html')+'-links.json',(json.dumps(sorted({urljoin(url,h) for h in parser.links}),ensure_ascii=False,indent=2)+'\n').encode(),url,'link_inventory'))
 return rows
items=[('pages/blog-'+kind+'.html','https://seed.bytedance.com/en/blog_list/'+kind,'official_index') for kind in ['foundation','visual','audio']]
items += [('papers/seed2.1-card.pdf','https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/seed2.1/Seed2_1_Model_Card.pdf','paper_pdf'),
 ('papers/seed2.0-card.pdf','https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/seed2/0214/Seed2.0%20Model%20Card.pdf','paper_pdf'),
 ('papers/seed1.8-card.pdf','https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/research/Seed-1.8-Modelcard.pdf','paper_pdf')]
files=[];failures=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 jobs={pool.submit(get,item):item for item in items}
 for job in concurrent.futures.as_completed(jobs):
  try:files+=job.result();print('CACHED '+jobs[job][0],flush=True)
  except Exception as error:failures.append({'item':jobs[job],'error':str(error)});print('FAILED '+jobs[job][0],flush=True)
(D/'index-acquisition.json').write_text(json.dumps({'files':files,'failures':failures,'scope':'Official family indexes and next-stage model-card snapshots; no paper-body reading credit'},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'files':len(files),'failures':len(failures)}))
