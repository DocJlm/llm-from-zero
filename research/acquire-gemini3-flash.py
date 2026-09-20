"""Preserve original Gemini3 Flash card/methodology; acquisition is not reading."""
from pathlib import Path
from urllib.request import urlopen,Request
import hashlib,json
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'.references/google-primary/gemini/original-flash-20260920';out.mkdir(parents=True,exist_ok=True)
records=[]
for name,url,views in [
    ('gemini-3-flash-card','https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-Flash-Model-Card.pdf',[3,4]),
    ('gemini-3-flash-methodology','https://deepmind.google/models/evals-methodology/gemini-3-flash',[]),
]:
    try:
        with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=45) as response:
            raw=response.read();resolved=response.url
    except Exception as error:
        records.append(dict(name=name,url=url,error=str(error)));continue
    path=out/(name+('.pdf' if raw.startswith(b'%PDF') else '.html'))
    with path.open('xb') as f:f.write(raw)
    row=dict(name=name,url=url,resolved_url=resolved,cache=path.relative_to(ROOT).as_posix(),
        sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),state='acquired_not_read')
    if raw.startswith(b'%PDF'):
        pdf=PdfReader(path);row['pages']=len(pdf.pages)
        pages=out/(name+'-pages');pages.mkdir(exist_ok=True)
        for i,page in enumerate(pdf.pages):
            (pages/f'page-{i+1:03d}.txt').write_text(page.extract_text() or '',encoding='utf-8')
        doc=pdfium.PdfDocument(path)
        if name.endswith('methodology'):views=list(range(len(doc)))
        for index in views:
            doc[index].render(scale=1.5).to_pil().save(pages/f'page-{index+1:03d}.png')
    records.append(row)
with (ROOT/'research/manifests/gemini-original-flash.json').open('x',encoding='utf-8') as f:
    json.dump(records,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(records,ensure_ascii=False,indent=2))
