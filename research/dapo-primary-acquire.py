"""Acquire official fixed papers and discovery pages; acquisition is not reading."""
from datetime import datetime,timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import urllib.request
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/dapo-primary'
MANIFEST=ROOT/'research/manifests/dapo-primary-acquisition.json'


def fetch(url,path):
    request=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research/1.0'})
    with urllib.request.urlopen(request,timeout=60) as r:raw=r.read();final=r.geturl()
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
    return {'url':url,'final_url':final,'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(raw).hexdigest(),'bytes':len(raw)}


def main():
    assert not MANIFEST.exists()
    sources=[]
    items=[
        ('https://arxiv.org/abs/2503.14476','arxiv-latest.html'),
        ('https://arxiv.org/abs/2503.14476v2','arxiv-v2.html'),
        ('https://proceedings.neurips.cc/paper_files/paper/2025/hash/a4277440d50f1f15d2cb4c14f7e0c0d2-Abstract-Conference.html','neurips-2025.html'),
        ('https://dapo-sia.github.io/','project.html'),
        ('https://raw.githubusercontent.com/BytedTsinghua-SIA/DAPO/33fe3176f0bb212588e84fc8ccf50dd554975144/README.md','official-repo-README.md'),
        ('https://arxiv.org/pdf/2503.14476v2','arxiv-v2/source.pdf'),
        ('https://proceedings.neurips.cc/paper_files/paper/2025/file/a4277440d50f1f15d2cb4c14f7e0c0d2-Paper-Conference.pdf','neurips-2025/source.pdf'),
    ]
    for url,name in items:sources.append(fetch(url,BASE/name))
    html=(BASE/'neurips-2025.html').read_text(encoding='utf-8')
    print('Supplement links:',[x for x in re.findall(r'href="([^"]+)"',html) if 'upplement' in x])
    documents=[]
    for name in ('arxiv-v2','neurips-2025'):
        folder=BASE/name
        reader=PdfReader(BytesIO((folder/'source.pdf').read_bytes()))
        for i,page in enumerate(reader.pages,1):
            with (folder/f'page-{i:03}.txt').open('x',encoding='utf-8') as f:f.write(page.extract_text(extraction_mode='layout'))
        if name=='neurips-2025':
            subprocess.run(['pdftoppm','-r','105','-png',str(folder/'source.pdf'),str(folder/'render')],check=True)
            for i in range(1,len(reader.pages)+1):
                matches=list(folder.glob(f'render-{i:02}.png'))+list(folder.glob(f'render-{i:03}.png'))
                assert len(matches)==1,(i,matches)
                matches[0].rename(folder/f'page-{i:03}.png')
        docs=[]
        for p in sorted(folder.glob('page-*')):docs.append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha256(p.read_bytes()).hexdigest()})
        documents.append({'name':name,'physical_pages':len(reader.pages),'status':'acquired_not_yet_read','derived':docs})
    payload={'acquired_utc':datetime.now(timezone.utc).isoformat(),'primary_version':'NeurIPS 2025 formal paper, 23 pages',
             'arxiv_latest':'v2, 2025-05-20, official current abstract page checked on 2026-09-20',
             'official_repo_commit':'33fe3176f0bb212588e84fc8ccf50dd554975144','sources':sources,'documents':documents,
             'limits':['Acquisition and text extraction are not reading.','No model weights or training.','Official README training branch must be separately resolved and bounded code fixed.']}
    with MANIFEST.open('x',encoding='utf-8') as f:json.dump(payload,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'documents':[{k:d[k] for k in ('name','physical_pages')} for d in documents],
                      'pdfs':[{k:s[k] for k in ('path','sha256')} for s in sources if s['path'].endswith('.pdf')]}))


if __name__=='__main__':main()
