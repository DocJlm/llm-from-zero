"""Fixed source acquisition only. Full reading is recorded separately."""
from pathlib import Path
from urllib.request import Request,urlopen
import hashlib,json
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'.references/google-primary/gemini/methods-fsf-20260920';out.mkdir(exist_ok=True,parents=True)
urls=[('gemini-3-pro-method','https://deepmind.google/models/evals-methodology/gemini-3-pro'),
 ('gemini-3-5-flash-method','https://deepmind.google/models/evals-methodology/gemini-3-5-flash'),
 ('gemini-3-6-flash-method','https://deepmind.google/models/evals-methodology/gemini-3-6-flash'),
 ('gemini-3-7-flash-method','https://deepmind.google/models/evals-methodology/gemini-3-7-flash'),
 ('gemini-3-pro-fsf','https://deepmind.google/models/fsf-reports/gemini-3-pro/'),
 ('gemini-3-7-flash-fsf','https://storage.googleapis.com/deepmind-media/gemini/gemini_3-7_flash_fsf_report.pdf')]
rows=[]
for name,url in urls:
    try:
        with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=40) as response:
            raw=response.read();resolved=response.url
    except Exception as error:
        rows.append(dict(name=name,url=url,error=str(error)));continue
    suffix='.pdf' if raw.startswith(b'%PDF') else '.html'
    path=out/(name+suffix)
    with path.open('xb') as f:f.write(raw)
    row=dict(name=name,url=url,resolved_url=resolved,cache=path.relative_to(ROOT).as_posix(),
        bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),state='acquired_not_read')
    if suffix=='.pdf':
        reader=PdfReader(path);row['pages']=len(reader.pages)
        pages=out/(name+'-pages');pages.mkdir(exist_ok=True)
        for i,p in enumerate(reader.pages):
            (pages/f'page-{i+1:03d}.txt').write_text(p.extract_text() or '',encoding='utf-8')
        if 'method' in name:
            doc=pdfium.PdfDocument(path)
            for i in range(len(doc)):doc[i].render(scale=1.5).to_pil().save(pages/f'page-{i+1:03d}.png')
    rows.append(row)
with (ROOT/'research/manifests/gemini-methods-fsf.json').open('x',encoding='utf-8') as f:
    json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(rows,ensure_ascii=False,indent=2))
