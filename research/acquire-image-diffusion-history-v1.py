"""Acquire official paper versions and extract old Notebook attachments; not reading."""
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import Request,urlopen
from urllib.parse import urljoin
from html.parser import HTMLParser
import base64,hashlib,json,subprocess,fitz
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-image-diffusion/history-v1'
MANIFEST=ROOT/'research/manifests/multimodal-image-diffusion-history-v1.json'
assert not OUT.exists() and not MANIFEST.exists()
OUT.mkdir(parents=True)
m={'started_at':datetime.now(timezone.utc).isoformat(),'scope':'acquisition/extraction only; reading separately recorded','files':[],'derived':[],'notebooks':[],'attachments':[],'failures':[],'complete':False,'model_weights_datasets_execution':False}
def identity(p):
 b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def save():MANIFEST.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def acquire(name,url):
 p=OUT/name
 try:
  with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-reading/1.0'}),timeout=60) as r: b=r.read(40000001);final=r.url
  assert len(b)<=40000000
  p.write_bytes(b);row=identity(p);row.update(url=url,final_url=final,reading_state='acquired_not_read');m['files'].append(row);save()
  print(json.dumps({'file':name,'bytes':len(b)}),flush=True);return p
 except Exception as e:
  m['failures'].append({'name':name,'url':url,'error':str(e)});save();raise
class Links(HTMLParser):
 def __init__(self):super().__init__();self.hrefs=[]
 def handle_starttag(self,tag,attrs):
  if tag=='a':
   for k,v in attrs:
    if k=='href':self.hrefs.append(v)
pages=[('diffusion2015','https://proceedings.mlr.press/v37/sohl-dickstein15.html'),
 ('score2019','https://papers.nips.cc/paper_files/paper/2019/hash/3001ef257407d5a371a96dcd947c7d93-Abstract.html'),
 ('improved2021','https://proceedings.mlr.press/v139/nichol21a.html')]
for name,url in pages:
 p=acquire(name+'.html',url);links=Links();links.feed(p.read_text(encoding='utf-8'))
 m.setdefault('publication_links',{})[name]=[urljoin(url,x).replace('http://proceedings.mlr.press','https://proceedings.mlr.press') for x in links.hrefs if '.pdf' in x]
save()
pdfs=[('diffusion2015.pdf','https://proceedings.mlr.press/v37/sohl-dickstein15.pdf'),
 ('diffusion2015-supp.pdf','https://proceedings.mlr.press/v37/sohl-dickstein15-supp.pdf'),
 ('score2019.pdf','https://papers.nips.cc/paper_files/paper/2019/file/3001ef257407d5a371a96dcd947c7d93-Paper.pdf'),
 ('improved2021.pdf','https://proceedings.mlr.press/v139/nichol21a/nichol21a.pdf')]
for name,url in pdfs:
 p=acquire(name,url);doc=fitz.open(p);folder=OUT/p.stem;folder.mkdir()
 subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(p),str(folder/'all.txt')],check=True)
 texts=(folder/'all.txt').read_text(encoding='utf-8').split('\f')
 assert len(texts)==len(doc)+1 and not texts[-1].strip()
 for i,page in enumerate(doc,1):
  (folder/f'page-{i:02}.txt').write_text(texts[i-1],encoding='utf-8')
  page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(folder/f'page-{i:02}.png')
 m.setdefault('page_counts',{})[p.stem]=len(doc)
 m['derived'] += [identity(f) for f in sorted(folder.iterdir())]
 save();print(json.dumps({'rendered':p.stem,'pages':len(doc),'read':False}),flush=True)
 if p.stem=='diffusion2015-supp':
  table=doc[4];table.set_rotation(90)
  rotated=folder/'page-05-landscape.png'
  table.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False).save(rotated)
  row=identity(rotated);row['method']='render PDF page5 with in-memory rotation90 at2x; source PDF unchanged'
  m['derived'].append(row);save()
old= json.loads((ROOT/'research/manifests/datawhalechina--llm-cookbook.json').read_text(encoding='utf-8'))
assert old['commit']=='92440ede735a6c450228cb924a5ee488a6ae6415'
cache=ROOT/'.references/datawhalechina/llm-cookbook'
images=OUT/'datawhale-attachments';images.mkdir()
seen={}
for n in ['3.','4.']:
 row=next(r for r in old['files'] if '选修-Evaluating and Debugging Generative AI/' in r['path'] and Path(r['path']).name.startswith(n) and r['path'].endswith('.ipynb'))
 p=cache/row['path'];b=p.read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==row['blob_sha']
 nb=json.loads(b);m['notebooks'].append({**identity(p),'commit':old['commit'],'blob_sha1':row['blob_sha'],'old_reading_record':row['reading_record'],'cells':len(nb['cells'])})
 for i,c in enumerate(nb['cells']):
  for attachment,payload in c.get('attachments',{}).items():
   assert set(payload)=={'image/png'},(i,attachment)
   encoded=payload['image/png'];data=base64.b64decode(''.join(encoded) if isinstance(encoded,list) else encoded,validate=True)
   sha=hashlib.sha256(data).hexdigest();file=images/(sha+'.png')
   if sha not in seen:file.write_bytes(data);seen[sha]=file.relative_to(ROOT).as_posix()
   m['attachments'].append({'notebook':p.relative_to(ROOT).as_posix(),'cell_zero_based':i,'attachment':attachment,'mime':'image/png','source_markdown':''.join(c.get('source',[])),'file':seen[sha],'bytes':len(data),'sha256':sha,'reading_state':'extracted_not_viewed'})
m['attachment_slots']=len(m['attachments']);m['unique_attachment_images']=len(seen)
m['derived'] += [identity(p) for p in sorted(images.iterdir())]
m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat();save()
print(json.dumps({'pages':m['page_counts'],'attachment_slots':m['attachment_slots'],'unique_images':len(seen),'reading_claim':False}),flush=True)
