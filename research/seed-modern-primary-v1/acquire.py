from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin
import concurrent.futures,hashlib,json,urllib.request,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-modern-primary-v1'
class Text(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.parts=[];self.links=[];self.images=[]
 def handle_starttag(self,tag,attrs):
  if tag in {'script','style','head'}:self.skip+=1
  a=dict(attrs)
  if not self.skip and tag in {'h1','h2','h3','h4','p','li','div','section','br'}:self.parts.append('\n')
  if not self.skip and tag=='a' and a.get('href'):self.links.append(a['href'])
  if not self.skip and tag=='img':self.images.append(a)
 def handle_endtag(self,tag):
  if tag in {'script','style','head'}:self.skip=max(0,self.skip-1)
  if not self.skip and tag in {'h1','h2','h3','h4','p','li','div','section'}:self.parts.append('\n')
 def handle_data(self,text):
  if not self.skip:self.parts.append(text)
def save(name,raw,url,kind):
 p=C/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(raw)
 return {'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'kind':kind,'reading_status_at_acquisition':'not_read'}
def get(item):
 name,url=item;opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
 with opener.open(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as response:raw=response.read()
 parser=Text();parser.feed(raw.decode('utf8'));text='\n'.join(x.strip() for x in ''.join(parser.parts).splitlines() if x.strip())+'\n'
 return [save('pages/'+name+'.html',raw,url,'official_page'),save('pages/'+name+'.txt',text.encode(),url,'derived_text'),save('pages/'+name+'-links.json',(json.dumps(sorted({urljoin(url,x) for x in parser.links}),indent=2)+'\n').encode(),url,'link_inventory'),save('pages/'+name+'-images.json',(json.dumps(parser.images,ensure_ascii=False,indent=2)+'\n').encode(),url,'image_inventory')]
items=[('seed1.6-tech-en','https://seed.bytedance.com/en/blog/introduction-to-techniques-used-in-seed1-6'),('seed1.6-tech-zh','https://seed.bytedance.com/zh/seed1_6'),('seed1.6-landing-en','https://seed.bytedance.com/en/seed1_6/'),('seed1.8-launch-en','https://seed.bytedance.com/en/blog/official-release-of-seed1-8-a-generalized-agentic-model'),('seed1.8-landing-zh','https://seed.bytedance.com/zh/seed1_8/')]
files=[];failures=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 jobs={pool.submit(get,item):item for item in items}
 for job in concurrent.futures.as_completed(jobs):
  try:files+=job.result();print('CACHED '+jobs[job][0],flush=True)
  except Exception as e:failures.append({'item':jobs[job],'error':str(e)})
out=C/'extracted/seed1.8';out.mkdir(parents=True,exist_ok=False);pdf=R/'.references/seed-intake-v1/papers/seed1.8-card.pdf'
subprocess.run(['pdftotext','-layout','-enc','UTF-8',str(pdf),str(out/'all.txt')],check=True)
pages=(out/'all.txt').read_text(encoding='utf8').split('\f')
if not pages[-1].strip():pages.pop()
assert len(pages)==48
for i,text in enumerate(pages,1):(out/f'page-{i:03d}.txt').write_text(text,encoding='utf8',newline='\n')
result={'files':files,'failures':failures,'extracted_pages':len(pages),'text_characters':sum(map(len,pages)),'full_reading_credit':0}
(D/'acquisition.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print({k:v for k,v in result.items() if k!='files'})
