"""Pin adopted research-method sources and repair the latest handoff's placement."""
from pathlib import Path
import ast,hashlib,json,urllib.request,subprocess
import fitz
from pypdf import PdfReader
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
def save(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(b.encode('utf-8') if isinstance(b,str) else b)
report=[]
tree=ast.parse((ROOT/'research/finalize-evidence-formal-v1.py').read_text(encoding='utf-8'))
intro=next(n.value.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='intro' for t in n.targets))
for name in ['HANDOFF.md','research/curriculum-multimodal.md']:
    p=ROOT/name;before=p.read_bytes();block=intro.replace('\n','\r\n').encode('utf-8');assert before.count(block)==1
    start=before.index(block);without=before.replace(block,b'',1);boundary=without.index(b'\n')+1
    # Use the actual first LF, including any preceding CR, never the first later CRLF.
    after=without[:boundary]+b'\n'+intro.encode('utf-8')+without[boundary:]
    assert after.replace(b'\n'+intro.encode('utf-8'),b'',1)==without
    marker='下方保留历史迁移记录。'.encode()
    if name=='HANDOFF.md':assert before.split(marker,1)[1]==after.split(marker,1)[1]
    p.write_bytes(after);report.append({'path':name,'before_sha256':sha(before),'after_sha256':sha(after),'old_prefix_line':before[:start].count(b'\n')+1,'new_prefix_line':3,'change':'relocate last turn prefix; preserve all other bytes'})
save(ROOT/'research/research-intake-handoff-repair-v1.json',json.dumps(report,ensure_ascii=False,indent=2)+'\n')
base=ROOT/'.references/research-methods/pineau-2021';base.mkdir(parents=True,exist_ok=False)
sources=[]
for name,url in [('paper.pdf','https://jmlr.org/papers/volume22/20-303/20-303.pdf'),('publication.html','https://jmlr.org/papers/v22/20-303.html'),('neurips-checklist.html','https://neurips.cc/public/guides/PaperChecklist')]:
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=40) as response:raw=response.read();resolved=response.geturl()
    save(base/name,raw);sources.append({'url':url,'resolved_url':resolved,'path':(base/name).relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':sha(raw),'reading_status':'acquired; actual reading recorded separately'})
reader=PdfReader(base/'paper.pdf');doc=fitz.open(base/'paper.pdf');assert len(reader.pages)==len(doc)==20
pages=[]
for i,p in enumerate(reader.pages,1):
    text=p.extract_text(extraction_mode='layout');save(base/f'page-{i:02d}.txt',text)
    pix=doc[i-1].get_pixmap(matrix=fitz.Matrix(1.4,1.4));pix.save(base/f'page-{i:02d}.png')
    pages.append({'page':i,'text_chars':len(text),'text_sha256':sha(text.encode('utf-8')),'png_sha256':sha((base/f'page-{i:02d}.png').read_bytes())})
soup=BeautifulSoup((base/'neurips-checklist.html').read_bytes(),'html.parser')
for el in soup(['script','style','nav']):el.decompose()
save(base/'neurips-checklist.txt',soup.get_text('\n',strip=True))
save(ROOT/'research/manifests/research-methods-intake-v1.json',json.dumps({'acquired_date':'2026-10-19','sources':sources,'paper_pages':pages,'tooling':{'pypdf':'layout extraction','render':'PyMuPDF 1.4x; page viewing recorded separately'},'scope':'source acquisition is not reading credit'},ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'handoff_repairs':report,'sources':sources,'pdf_pages':len(pages)},ensure_ascii=False))
