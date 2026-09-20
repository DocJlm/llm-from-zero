"""Fetch three pinned distillation papers and render them; acquisition is not reading."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import urllib.request
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/distillation-primary'
ITEMS=[
    ('hinton-v1','1503.02531v1','https://arxiv.org/abs/1503.02531v1','https://arxiv.org/pdf/1503.02531v1'),
    ('sequence-level-acl2016','D16-1139 final EMNLP 2016','https://aclanthology.org/D16-1139/','https://aclanthology.org/D16-1139.pdf'),
    ('gkd-v3','2306.13649v3','https://arxiv.org/abs/2306.13649','https://arxiv.org/pdf/2306.13649v3'),
]

def ident(path):
    body=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(body),'sha256':sha256(body).hexdigest()}

def fetch(url):
    request=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research/1.0'})
    with urllib.request.urlopen(request,timeout=45) as response:return response.read(),response.geturl()

def acquire(item):
    name,version,metadata_url,pdf_url=item
    folder=BASE/name;folder.mkdir(parents=True,exist_ok=False)
    meta,meta_resolved=fetch(metadata_url)
    (folder/'metadata.html').write_bytes(meta)
    body,resolved=fetch(pdf_url)
    assert body.startswith(b'%PDF')
    source=folder/'source.pdf';source.write_bytes(body)
    return {'name':name,'version':version,'metadata_url':metadata_url,'metadata_resolved':meta_resolved,
            'pdf_url':pdf_url,'pdf_resolved':resolved,'source':source,'folder':folder}

def main():
    with ThreadPoolExecutor(max_workers=3) as pool:items=list(pool.map(acquire,ITEMS))
    records=[]
    for item in items:
        source=item.pop('source');folder=item.pop('folder')
        reader=PdfReader(source);render=pdfium.PdfDocument(source)
        if item['name']=='sequence-level-acl2016':assert len(reader.pages)==11
        pages=[]
        for number,page in enumerate(reader.pages,1):
            txt=folder/f'page-{number:03}.txt';png=folder/f'page-{number:03}.png'
            txt.write_text(page.extract_text(extraction_mode='layout'),encoding='utf-8')
            render[number-1].render(scale=1.6).to_pil().save(png)
            pages.append({'physical_page':number,'text':ident(txt),'image':ident(png)})
        records.append({**item,'pdf':ident(source),'metadata_snapshot':ident(folder/'metadata.html'),
                        'pages':pages,'page_count':len(pages),'reading_status':'acquired_only_not_read'})
    target=ROOT/'research/manifests/distillation-primary-acquisition.json'
    with target.open('x',encoding='utf-8') as handle:
        json.dump({'acquired_utc':datetime.now(timezone.utc).isoformat(),'papers':records,
                   'scope':'Versioned primary PDFs, source metadata, page text and PNGs; no claim of reading from acquisition.'},handle,ensure_ascii=False,indent=2)
        handle.write('\n')
    print(json.dumps([{k:v for k,v in item.items() if k!='pages'} for item in records],ensure_ascii=False,indent=2))

if __name__=='__main__':main()
