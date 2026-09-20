"""Pin source PDFs and render pages. Acquisition is not full-text reading."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from urllib.request import Request,urlopen
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[2]
ITEMS={'mqa-v1':'1911.02150v1','gqa-v3':'2305.13245v3','roformer-v5':'2104.09864v5','pi-v2':'2306.15595v2'}


def main():
    records=[]
    for name,version in ITEMS.items():
        dest=ROOT/'.references/attention-positions'/name
        dest.mkdir(parents=True,exist_ok=False)
        url='https://arxiv.org/pdf/'+version
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-research/1.0'}),timeout=90) as response:
            payload=response.read()
        assert payload.startswith(b'%PDF'),url
        file=dest/'source.pdf'
        file.write_bytes(payload)
        reader=PdfReader(file)
        pages=[]
        for i,page in enumerate(reader.pages,1):
            text=page.extract_text(extraction_mode='layout')
            p=dest/f'page-{i:03}.txt'
            p.write_text(text,encoding='utf8')
            pages.append({'page':i,'text_path':p.relative_to(ROOT).as_posix(),'text_chars':len(text)})
        renderer=shutil.which('pdftoppm')
        assert renderer,'pdftoppm unavailable'
        subprocess.run([renderer,'-r','120','-png',str(file),str(dest/'page')],check=True)
        records.append({'name':name,'version':version,'url':url,'path':file.relative_to(ROOT).as_posix(),
                        'sha256':hashlib.sha256(payload).hexdigest(),'bytes':len(payload),'pages':len(reader.pages),
                        'page_texts':pages,'render_dpi':120,'status':'acquired_not_read'})
        print(name,len(reader.pages),hashlib.sha256(payload).hexdigest(),flush=True)
    out=ROOT/'research/reading/attention-positions-source-manifest.json'
    with out.open('x',encoding='utf8') as f:
        json.dump({'acquired_utc':datetime.now(timezone.utc).isoformat(),'sources':records},f,ensure_ascii=False,indent=2)
        f.write('\n')


if __name__=='__main__':main()
