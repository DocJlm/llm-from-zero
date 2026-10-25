from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin
import concurrent.futures,datetime,hashlib,json,os,subprocess,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-intake-v1'
env=os.environ.copy();env['HTTPS_PROXY']='http://127.0.0.1:7897'
def fetch(url):
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
 with opener.open(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as r:return r.read()
def save(name,raw,url,kind,extra=None):
 p=C/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(raw)
 return {'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'kind':kind,'reading_status_at_acquisition':'not_read',**(extra or {})}
def gh(endpoint):return json.loads(subprocess.check_output(['gh','api',endpoint],env=env))
def repository(full):
 meta=gh('repos/'+full);commit=gh('repos/'+full+'/commits/'+meta['default_branch']);tree=gh('repos/'+full+'/git/trees/'+commit['commit']['tree']['sha']+'?recursive=1');assert not tree.get('truncated')
 name=full.split('/')[-1];identity={'repository':full,'branch':meta['default_branch'],'commit':commit['sha'],'tree':commit['commit']['tree']['sha'],'committed_at':commit['commit']['committer']['date']}
 records=[save('metadata/'+name+'-identity.json',(json.dumps(identity,indent=2)+'\n').encode(),'https://api.github.com/repos/'+full,'repository_identity'),save('metadata/'+name+'-tree.json',(json.dumps(tree,indent=2)+'\n').encode(),'https://api.github.com/repos/'+full+'/git/trees/'+identity['tree']+'?recursive=1','repository_tree')]
 by={row['path']:row for row in tree['tree'] if row['type']=='blob'};selected=[]
 for rel in ['README.md','README_zh.md','LICENSE','LICENSE.txt','seed-thinking-v1.5.pdf']:
  if rel not in by:continue
  url='https://raw.githubusercontent.com/'+full+'/'+identity['commit']+'/'+rel;raw=fetch(url);assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==by[rel]['sha']
  records.append(save('repos/'+name+'/'+rel,raw,url,'repository_file',{'git_blob':by[rel]['sha'],'commit':identity['commit']}));selected.append(rel)
 print(json.dumps({'repo':full,'commit':identity['commit'],'files':selected}),flush=True)
 return {'identity':identity,'selected_files':selected,'blob_count':len(by)},records
class PageText(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.parts=[];self.links=[]
 def handle_starttag(self,tag,attrs):
  if tag in {'script','style','head'}:self.skip+=1
  if not self.skip and tag in {'h1','h2','h3','h4','p','li','br','tr','div','section'}:self.parts.append('\n')
  if not self.skip and tag=='a':
   href=dict(attrs).get('href')
   if href:self.links.append(href)
 def handle_endtag(self,tag):
  if tag in {'script','style','head'}:self.skip=max(0,self.skip-1)
  if not self.skip and tag in {'h1','h2','h3','h4','p','li','tr','div','section'}:self.parts.append('\n')
 def handle_data(self,data):
  if not self.skip:self.parts.append(data)
def page(item):
 name,url=item;raw=fetch(url);records=[save('pages/'+name+'.html',raw,url,'official_page')]
 parser=PageText();parser.feed(raw.decode('utf8'));lines=[line.strip() for line in ''.join(parser.parts).splitlines() if line.strip()]
 records.append(save('pages/'+name+'.txt',('\n'.join(lines)+'\n').encode(),url,'derived_page_text',{'lines':len(lines)}))
 links=sorted({urljoin(url,h) for h in parser.links});records.append(save('pages/'+name+'-links.json',(json.dumps(links,ensure_ascii=False,indent=2)+'\n').encode(),url,'link_inventory'))
 print(json.dumps({'page':name,'text_lines':len(lines),'links':len(links)}),flush=True);return records
records=[];repos=[];failures=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 for data,rows in pool.map(repository,['ByteDance-Seed/Seed-Thinking-v1.5','ByteDance-Seed/seed-oss']):repos.append(data);records+=rows
pages=[('portfolio','https://seed.bytedance.com/en/seed_model_portfolio'),('research','https://seed.bytedance.com/en/research/'),
 ('doubao-1.5-pro','https://seed.bytedance.com/en/doubao_1_5_pro'),('seed1.6','https://seed.bytedance.com/en/seed1_6'),
 ('seed1.8','https://seed.bytedance.com/en/seed1_8'),('seed2.0','https://seed.bytedance.com/en/blog/seed-2-0-official-launch'),('seed2.1','https://seed.bytedance.com/en/seed2_1')]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 jobs={pool.submit(page,item):item for item in pages}
 for job in concurrent.futures.as_completed(jobs):
  try:records+=job.result()
  except Exception as e:failures.append({'item':jobs[job],'error':str(e)});print('PAGE_FAILURE '+str(jobs[job]),flush=True)
for version in ['2504.13914v3']:
 for suffix,prefix in [('pdf','pdf'),('html','abs')]:
  url='https://arxiv.org/'+prefix+'/'+version;raw=fetch(url)
  if suffix=='pdf':assert raw.startswith(b'%PDF-')
  records.append(save('papers/'+version+'.'+suffix,raw,url,'paper_pdf' if suffix=='pdf' else 'paper_metadata',{'version':version}))
result={'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'repositories':repos,'files':records,'failures':failures,'scope':'Public snapshots and metadata only; no weights, no new installations, no reading credit from acquisition'}
(D/'acquisition.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'files':len(records),'failures':len(failures),'repositories':len(repos)}))
