"""Acquire TRPO v5 primary files; extraction is not reading."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import urllib.request
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.references/trust-region-primary/trpo-v5'
MANIFEST=ROOT/'research/manifests/trust-region-primary-acquisition.json'

def rec(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(b).hexdigest(),'bytes':len(b)}

def main():
    assert not DEST.exists() and not MANIFEST.exists()
    DEST.mkdir(parents=True)
    sources=[]
    for name,url in [('arxiv-latest.html','https://arxiv.org/abs/1502.05477'),('arxiv-v5.html','https://arxiv.org/abs/1502.05477v5'),('source.pdf','https://arxiv.org/pdf/1502.05477v5')]:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research/1.0'}),timeout=45) as response:
            b=response.read(); final=response.geturl()
        if name.endswith('.pdf'): assert b.startswith(b'%PDF')
        p=DEST/name
        with p.open('xb') as f:f.write(b)
        sources.append(dict(rec(p),url=url,final_url=final))
    pdf=PdfReader(DEST/'source.pdf')
    assert len(pdf.pages)==16
    for i,page in enumerate(pdf.pages,1):
        with (DEST/f'page-{i:03}.txt').open('x',encoding='utf-8',newline='\n') as f:
            f.write(page.extract_text(extraction_mode='layout'))
    subprocess.run(['pdftoppm','-r','105','-png',str(DEST/'source.pdf'),str(DEST/'render')],check=True)
    pages=[]
    for i in range(1,17):
        source=DEST/f'render-{i:02}.png'; target=DEST/f'page-{i:03}.png'
        source.rename(target)
        pages.append({'physical_page':i,'status':'acquired_not_read','artifacts':[rec(DEST/f'page-{i:03}.txt'),rec(target)]})
    packet={'schema':'trust-region-primary-acquisition-v1','acquired_utc':datetime.now(timezone.utc).isoformat(),'title':'Trust Region Policy Optimization','arxiv_id':'1502.05477','selected_version':'v5','version_date':'2017-04-20','first_version_date':'2015-02-19','latest_official_version_at_acquisition':'v5','version_basis':'Official arxiv abstract history accessed using web and downloaded metadata','physical_pages':16,'sources':sources,'pages':pages,'limits':['Download and extraction are not personal full reading.','Paper reading ledger will be separate.']}
    with MANIFEST.open('x',encoding='utf-8',newline='\n') as f:json.dump(packet,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'pages':16,'pdf':sources[-1],'manifest':rec(MANIFEST)}))

if __name__=='__main__':main()
