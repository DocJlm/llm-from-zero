"""Acquire fixed GAE v6 PDF and render pages. Acquisition is not reading."""
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import urllib.request
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
PAPER=ROOT/'.references/gae-primary/paper'
MANIFEST=ROOT/'research/manifests/gae-primary-acquisition.json'


def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research/1.0'})
    with urllib.request.urlopen(req,timeout=60) as response:
        return response.read(),response.geturl()


def main():
    assert not PAPER.exists() and not MANIFEST.exists(), 'Preserve prior acquisition'
    PAPER.mkdir(parents=True)
    records=[]
    for name,url in [
        ('arxiv-latest.html','https://arxiv.org/abs/1506.02438'),
        ('arxiv-v6.html','https://arxiv.org/abs/1506.02438v6'),
        ('source.pdf','https://arxiv.org/pdf/1506.02438v6'),
    ]:
        raw,final_url=fetch(url)
        if name.endswith('.pdf'): assert raw.startswith(b'%PDF')
        with (PAPER/name).open('xb') as f:f.write(raw)
        records.append({'path':str((PAPER/name).relative_to(ROOT)).replace('\\','/'),'url':url,'final_url':final_url,'sha256':sha256(raw).hexdigest(),'bytes':len(raw)})
    reader=PdfReader(BytesIO((PAPER/'source.pdf').read_bytes()))
    assert len(reader.pages)==14
    for i,page in enumerate(reader.pages,1):
        raw=page.extract_text(extraction_mode='layout').encode('utf-8')
        with (PAPER/f'page-{i:03}.txt').open('xb') as f:f.write(raw)
    subprocess.run(['pdftoppm','-r','95','-png',str(PAPER/'source.pdf'),str(PAPER/'render')],check=True)
    pages=[]
    for i in range(1,15):
        candidates=list(PAPER.glob(f'render-{i:02}.png'))+list(PAPER.glob(f'render-{i:03}.png'))
        assert len(candidates)==1,(i,candidates)
        candidates[0].rename(PAPER/f'page-{i:03}.png')
        artifacts=[]
        for ext in ('txt','png'):
            p=PAPER/f'page-{i:03}.{ext}'
            artifacts.append({'path':str(p.relative_to(ROOT)).replace('\\','/'),'sha256':sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size})
        pages.append({'physical_page':i,'status':'acquired_not_yet_read','artifacts':artifacts})
    doc={'schema':'gae-primary-acquisition-v1','acquired_utc':datetime.now(timezone.utc).isoformat(),'arxiv_id':'1506.02438','selected_version':'v6','version_date':'2018-10-20','latest_official_version_at_acquisition':'v6','version_basis':'Official arxiv abstract page viewed via web and archived; history lists v1 2015-06-08 through v6 2018-10-20.','physical_pages':14,'sources':records,'pages':pages,'limits':['Download, extraction and rendering are not full reading.','Personal reading will be logged page by page separately.']}
    with MANIFEST.open('x',encoding='utf-8',newline='\n') as f:json.dump(doc,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'pages':14,'pdf_sha256':records[-1]['sha256'],'manifest_sha256':sha256(MANIFEST.read_bytes()).hexdigest()}))


if __name__=='__main__':main()
