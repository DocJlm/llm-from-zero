"""Get fixed primary PDFs and page images. Acquisition never implies reading."""
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urljoin
from html.parser import HTMLParser
from datetime import datetime,timezone
import hashlib,json,subprocess,fitz

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-latent-image/primary-v1'
MANIFEST=ROOT/'research/manifests/multimodal-latent-image-primary-v1.json'
assert not OUT.exists() and not MANIFEST.exists()
OUT.mkdir(parents=True)
m={'started_at':datetime.now(timezone.utc).isoformat(),'scope':'Primary document acquisition and page rendering, reading separately recorded','files':[],'derived':[],'failures':[],'complete':False,
   'prior_web_observation':'CVF publication HTML web.open returned403; public PDF appeared in search. Try ordinary direct retrieval, retain errors.',
   'model_weights_datasets_execution':False}
def identity(p):
 b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def save():MANIFEST.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def acquire(name,url):
 try:
  with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-reading/1.0'}),timeout=60) as r:
   b=r.read(100000001);final=r.url;mime=r.headers.get('Content-Type')
  assert len(b)<=100000000
  p=OUT/name;p.write_bytes(b);m['files'].append({**identity(p),'url':url,'final_url':final,'mime':mime,'reading_state':'acquired_not_read'});save()
  print(json.dumps({'file':name,'bytes':len(b)}),flush=True);return p
 except Exception as e:
  m['failures'].append({'file':name,'url':url,'error':str(e)});save();raise
class Links(HTMLParser):
 def __init__(self):super().__init__();self.hrefs=[]
 def handle_starttag(self,tag,attrs):
  if tag=='a':self.hrefs += [v for k,v in attrs if k=='href' and v]
pub='https://openaccess.thecvf.com/content/CVPR2022/html/Rombach_High-Resolution_Image_Synthesis_With_Latent_Diffusion_Models_CVPR_2022_paper.html'
html=acquire('ldm-cvpr2022.html',pub);links=Links();links.feed(html.read_text(encoding='utf-8'))
pdf_links=[urljoin(pub,x) for x in links.hrefs if x.endswith('.pdf')]
m['ldm_pdf_links']=pdf_links;save()
main=next(x for x in pdf_links if '_paper.pdf' in x)
supp=next(x for x in pdf_links if '_supplemental.pdf' in x)
acquire('vae-arxiv-v11.html','https://arxiv.org/abs/1312.6114v11')
acquire('cfg-arxiv-v1.html','https://arxiv.org/abs/2207.12598v1')
for name,url in [('ldm-cvpr2022.pdf',main),('ldm-cvpr2022-supp.pdf',supp),
                 ('vae-v11.pdf','https://arxiv.org/pdf/1312.6114v11'),('cfg-v1.pdf','https://arxiv.org/pdf/2207.12598v1')]:
 p=acquire(name,url);assert p.read_bytes().startswith(b'%PDF-')
 doc=fitz.open(p);folder=OUT/p.stem;folder.mkdir()
 subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(p),str(folder/'all.txt')],check=True)
 chunks=(folder/'all.txt').read_text(encoding='utf-8').split('\f');assert len(chunks)==len(doc)+1 and not chunks[-1].strip()
 for i,page in enumerate(doc,1):
  (folder/f'page-{i:02}.txt').write_text(chunks[i-1],encoding='utf-8')
  page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(folder/f'page-{i:02}.png')
 m.setdefault('page_counts',{})[p.stem]=len(doc)
 m['derived'] += [identity(f) for f in sorted(folder.iterdir())];save()
 print(json.dumps({'rendered':p.stem,'pages':len(doc),'reading_claim':False}),flush=True)
m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat();save()
print(json.dumps({'complete':True,'pages':m['page_counts'],'reading_claim':False}),flush=True)
