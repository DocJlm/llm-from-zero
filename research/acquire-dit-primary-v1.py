"""Acquire fixed DiT primary sources and render PDFs; acquisition is not reading."""
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import Request,urlopen
import hashlib,json,subprocess
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-dit/primary-v1'
MANIFEST=ROOT/'research/manifests/multimodal-dit-primary-v1.json'
COMMIT='ed81ce2229091fd4ecc9a223645f95cf379d582b'
assert not OUT.exists() and not MANIFEST.exists()
OUT.mkdir(parents=True)
m=dict(started_at=datetime.now(timezone.utc).isoformat(),scope='Acquisition and rendering only, not reading',
       repository='facebookresearch/DiT',commit=COMMIT,files=[],derived=[],failures=[],complete=False,
       preliminary_web_failure='web open of official HTML returned403; direct public HTML retrieval later returned200',
       weight_downloads=0,model_runs=0)
def identity(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save():MANIFEST.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def acquire(name,url):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
    try:
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-research/1.0'}),timeout=45) as response:
            data=response.read(40000001);final=response.url
        assert len(data)<=40000000
        p.write_bytes(data);r=identity(p);r.update(url=url,final_url=final,reading_state='acquired_not_read');m['files'].append(r);save()
        print(json.dumps(dict(file=name,bytes=len(data))),flush=True);return p
    except Exception as error:
        m['failures'].append(dict(name=name,url=url,error=str(error)));save();raise
base='https://openaccess.thecvf.com/content/ICCV2023/'
acquire('publication.html',base+'html/Peebles_Scalable_Diffusion_Models_with_Transformers_ICCV_2023_paper.html')
pdfs=[('dit-formal.pdf',base+'papers/Peebles_Scalable_Diffusion_Models_with_Transformers_ICCV_2023_paper.pdf'),
      ('dit-supp.pdf',base+'supplemental/Peebles_Scalable_Diffusion_Models_ICCV_2023_supplemental.pdf')]
for name,url in pdfs:
    pdf=acquire(name,url);folder=OUT/pdf.stem;folder.mkdir();count=len(PdfReader(pdf).pages)
    subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(pdf),str(folder/'all.txt')],check=True)
    subprocess.run(['pdftoppm','-r','120','-png',str(pdf),str(folder/'page')],check=True,stdout=subprocess.DEVNULL)
    texts=(folder/'all.txt').read_text(encoding='utf-8').split('\f');assert len(texts)==count+1 and not texts[-1].strip()
    for i,part in enumerate(texts[:-1],1):(folder/f'page-{i:02}.txt').write_text(part,encoding='utf-8')
    m.setdefault('page_counts',{})[pdf.stem]=count;m['derived'] += [identity(p) for p in sorted(folder.iterdir())];save()
    print(json.dumps(dict(rendered=name,pages=count,read=False)),flush=True)
for name in ['models.py','train.py','sample.py','sample_ddp.py','download.py','environment.yml','README.md','LICENSE.txt']:
    acquire('repo/'+name,f'https://raw.githubusercontent.com/facebookresearch/DiT/{COMMIT}/{name}')
tree=json.loads(subprocess.check_output(['gh','api',f'repos/facebookresearch/DiT/git/trees/{COMMIT}?recursive=1']))
assert not tree.get('truncated');p=OUT/'tree.json';p.write_text(json.dumps(tree,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
m['tree']=identity(p);m['derived'].append(identity(p));m['tree_entries']=len(tree['tree'])
m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat();save()
print(json.dumps(dict(complete=True,pages=m['page_counts'],files=len(m['files']),tree_entries=m['tree_entries'],read=False)),flush=True)
