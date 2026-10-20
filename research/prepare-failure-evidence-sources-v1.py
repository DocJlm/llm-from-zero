from pathlib import Path
import datetime,hashlib,json,urllib.request
import fitz
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/research-methods/failure-evidence-v1';OUT.mkdir(parents=True,exist_ok=False)
url='https://pure.tue.nl/ws/portalfiles/portal/80918653/lakeequi2017.pdf'
req=urllib.request.Request(url,headers={'User-Agent':'LLM-from-zero educational source archive'})
with urllib.request.urlopen(req,timeout=45) as response:
    data=response.read();final=response.url;status=response.status
assert data.startswith(b'%PDF')
pdf=OUT/'lakens-2017.pdf';pdf.write_bytes(data)
reader=PdfReader(pdf);assert len(reader.pages)==9
doc=fitz.open(pdf)
records=[]
def ident(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
for i,page in enumerate(reader.pages):
    txt=OUT/f'page-{i+1:02d}.txt';txt.write_text(page.extract_text(extraction_mode='layout'),encoding='utf-8')
    png=OUT/f'page-{i+1:02d}.png';doc[i].get_pixmap(matrix=fitz.Matrix(1.45,1.45)).save(png)
    records.append({'physical_page':i+1,'text':ident(txt),'image':ident(png),'state':'extracted/rendered, not automatically read'})
manifest={'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'url':url,'final_url':final,'status':status,
    'version':'institutional cover + 8-page publisher version, journal pages355-362, 2017',
    'pdf':ident(pdf),'pages':records,'state':'acquired; adopted reading scope recorded separately',
    'failed_web_entry':{'url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC5502906/','result':'web open returned browser-check/reCAPTCHA; not treated as a full article read'}}
target=ROOT/'research/manifests/failure-evidence-sources-v1.json'
assert not target.exists();target.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'pdf_bytes':len(data),'physical_pages':9,'sha256':manifest['pdf']['sha256'],'reading_credit':False}))
